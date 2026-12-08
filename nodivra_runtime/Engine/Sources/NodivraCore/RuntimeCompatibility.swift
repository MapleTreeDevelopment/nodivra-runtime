import Foundation

/// A bounded, data-only request. HA evaluates its own solar calendar read-only.
/// Existing zero-offset day/night conditions continue using sun.sun directly.
public struct RuntimeSunCondition: Codable, Equatable, Sendable {
    public let key: String
    public let configuration: ConfigValue
    public init?(configuration: ConfigValue) {
        guard let c = configuration.object, c["condition"]?.string == "sun",
              Set(c.keys).isSubset(of: ["condition", "before", "after", "before_offset", "after_offset", "alias", "enabled"]),
              c["enabled"]?.bool != false,
              let beforeOffset = Self.offset(c["before_offset"]), let afterOffset = Self.offset(c["after_offset"]) else { return nil }
        let before = c["before"]?.string, after = c["after"]?.string
        guard before != nil || after != nil,
              c["before"] == nil || ["sunrise", "sunset"].contains(before ?? ""),
              c["after"] == nil || ["sunrise", "sunset"].contains(after ?? ""),
              before != nil || c["before_offset"] == nil,
              after != nil || c["after_offset"] == nil else { return nil }
        func token(_ n: Int) -> String { n < 0 ? "m\(-n)" : "p\(n)" }
        key = "nodivra_sun.\(after ?? "none")_\(token(afterOffset))_\(before ?? "none")_\(token(beforeOffset))"
        var normalized: [String: ConfigValue] = ["condition": .string("sun")]
        if let before { normalized["before"] = .string(before); normalized["before_offset"] = .number(Double(beforeOffset)) }
        if let after { normalized["after"] = .string(after); normalized["after_offset"] = .number(Double(afterOffset)) }
        self.configuration = .object(normalized)
    }
    /// Keep the established horizon-state behavior, including polar days.
    public var legacyHorizonState: String? {
        guard let c = configuration.object, c["before_offset"]?.number == 0, c["after_offset"]?.number == 0 else { return nil }
        if c["after"]?.string == "sunset", c["before"]?.string == "sunrise" { return "below_horizon" }
        if c["after"]?.string == "sunrise", c["before"]?.string == "sunset" { return "above_horizon" }
        return nil
    }
    private static func offset(_ value: ConfigValue?) -> Int? {
        guard let value else { return 0 }
        let seconds: Double
        if let number = value.number { seconds = number }
        else if let text = value.string {
            guard text.range(of: "^[+-]?[0-9]{1,3}:[0-5][0-9](:[0-5][0-9])?$", options: .regularExpression) != nil else { return nil }
            let parts = text.trimmingCharacters(in: CharacterSet(charactersIn: "+-")).split(separator: ":").compactMap { Double($0) }
            seconds = (parts[0] * 3600 + parts[1] * 60 + (parts.count == 3 ? parts[2] : 0)) * (text.hasPrefix("-") ? -1 : 1)
        } else if let map = value.object {
            let factors: [String: Double] = ["days": 86400, "hours": 3600, "minutes": 60, "seconds": 1, "milliseconds": 0.001]
            guard !map.isEmpty, Set(map.keys).isSubset(of: Set(factors.keys)), map.values.allSatisfy({ $0.number?.isFinite == true }) else { return nil }
            seconds = map.reduce(0) { $0 + ($1.value.number ?? 0) * (factors[$1.key] ?? 0) }
        } else { return nil }
        guard seconds.isFinite, abs(seconds) <= 86400, seconds.rounded() == seconds else { return nil }
        return Int(seconds)
    }
    public static func inConfiguration(_ config: ConfigValue) -> [Self] {
        if let condition = Self(configuration: config) { return condition.legacyHorizonState == nil ? [condition] : [] }
        if let array = config.array { return array.flatMap(inConfiguration) }
        guard let c = config.object, c["enabled"]?.bool != false else { return [] }
        let type = c["condition"]?.string ?? ["and", "or", "not"].first { c[$0] != nil } ?? ""
        guard ["and", "or", "not"].contains(type) else { return [] }
        return inConfiguration(c["conditions"] ?? c[type] ?? .null)
    }
    public static func inBlock(_ block: Block) -> [Self] {
        if block.kind == .haCondition { return inConfiguration(block.configuration) }
        return []
    }
    public static func inGraph(_ graph: AutomationGraph) -> [Self] {
        var seen = Set<String>()
        return graph.blocks.flatMap(inBlock).filter { seen.insert($0.key).inserted }
    }
}

/// Informational only: warnings never change graph validity or migrate a block.
public struct RuntimeCompatibilityNotice: Codable, Equatable, Identifiable, Sendable {
    public let blockID: UUID
    public let code: String
    public let title: String
    public let message: String
    public var id: String { blockID.uuidString + ":" + code }
    public static func inGraph(_ graph: AutomationGraph, catalog: RuntimeBlockCatalog = .local) -> [Self] {
        graph.blocks.flatMap { block -> [Self] in
            var result: [Self] = []
            if let saved = block.runtimeDefinition, catalog.definition(id: saved.id, version: saved.version) == saved,
               let latest = catalog.descriptors.first(where: { $0.id == saved.id })?.runtimeDefinition,
               latest.version > saved.version {
                result.append(.init(blockID: block.id, code: "block_update_available", title: "Aktualisierung empfohlen",
                                    message: "Die gespeicherte Bausteinversion bleibt unverändert ausführbar. Eine neuere Version ist verfügbar. Einstellungen vor einer bewussten Umstellung vergleichen."))
            }
            if !RuntimeSunCondition.inBlock(block).isEmpty {
                result.append(.init(blockID: block.id, code: "sun_offset_ha", title: "Sonnenversatz · Runtime 0.21.1",
                                    message: "Der gespeicherte Versatz bleibt erhalten. Home Assistant wertet die Sonnenbedingung aus. Ohne aktuelle Antwort bleibt dieser Zweig unbekannt; unabhängige Zweige laufen weiter. Die Simulation benötigt einen vorgegebenen Sonnenzustand."))
            }
            return result
        }
    }
}
