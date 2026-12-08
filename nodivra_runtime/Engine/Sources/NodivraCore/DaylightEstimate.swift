import Foundation

/// A relative outdoor daylight estimate, not illuminance and not indoor sensor feedback.
/// The same deterministic calculation is used by the inspector, simulation and runtime.
public struct DaylightEstimate: Codable, Equatable, Sendable {
    public static let reportedAttribute = "_nodivra_reported_at"
    public var solarElevation: Double?
    public var cloudCoverage: Double?
    public var daylightPercent: Double?
    public var targetBrightness: Double?
    public var weatherAgeMinutes: Double?
    public var weatherCurrent = false
    public var conditionBased = false
    public var summary: String

    public static var parameters: [PLCParameter] {
        [.init("locationName", "Standortname", ""),
         .init("latitude", "Breitengrad", 0, -90...90), .init("longitude", "Längengrad", 0, -180...180),
         .init("weatherEntity", "Wetterentität am Standort", ""),
         .init("maxWeatherAge", "Wetterdaten höchstens alt · min", 120, 15...1440),
         .init("weatherFallback", "Bei fehlenden Wetterdaten", "Keine Ausgabe", ["Keine Ausgabe", "Nur Sonnenstand"]),
         .init("darkIndex", "Dunkel · Tageslichtindex", 10, 0...100), .init("darkBrightness", "Dunkel · Lampenhelligkeit %", 70, 0...100),
         .init("mediumIndex", "Mittel · Tageslichtindex", 50, 0...100), .init("mediumBrightness", "Mittel · Lampenhelligkeit %", 40, 0...100),
         .init("brightIndex", "Hell · Tageslichtindex", 90, 0...100), .init("brightBrightness", "Hell · Lampenhelligkeit %", 0, 0...100),
         .init("interval", "Anpassungsintervall · s", 60, 10...3600),
         .init("step", "Maximale Änderung · Prozentpunkte", 100, 1...100)]
    }

    public static func configurationIssue(_ block: Block) -> String? {
        guard !block.text("locationName").trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              block.number("latitude").isFinite, (-90...90).contains(block.number("latitude")),
              block.number("longitude").isFinite, (-180...180).contains(block.number("longitude")) else {
            return "Wähle einen Standort mit gültigen Koordinaten."
        }
        guard block.text("weatherEntity").range(of: "^weather\\.[a-z0-9_]+$", options: .regularExpression) != nil else {
            return "Wähle eine Wetterentität für diesen Standort."
        }
        guard block.number("darkIndex", 10) < block.number("mediumIndex", 50),
              block.number("mediumIndex", 50) < block.number("brightIndex", 90) else {
            return "Die Tageslichtpunkte müssen aufsteigend sein: Dunkel < Mittel < Hell."
        }
        return nil
    }

    public static func evaluate(_ block: Block, states: [String: String], date: Date) -> Self {
        if let issue = configurationIssue(block) { return .init(summary: issue) }
        // Validate independently of compilation: the inspector also evaluates incomplete edits.
        for parameter in parameters {
            if let range = parameter.range {
                guard let number = (block.options[parameter.key] ?? parameter.initial).number,
                      number.isFinite, range.contains(number) else { return .init(summary: "Prüfe die Tageslicht-Einstellungen.") }
            }
        }
        let elevation = sunElevation(date: date, latitude: block.number("latitude"), longitude: block.number("longitude"))
        guard elevation.isFinite else { return .init(summary: "Prüfe die Tageslicht-Einstellungen.") }
        var result = Self(solarElevation: elevation, summary: "Wetterdaten fehlen · Ausgabe pausiert.")
        let entity = block.text("weatherEntity")
        let state = states[entity] ?? "unavailable"
        if let timestamp = states[entity + "#" + reportedAttribute].flatMap(Double.init), timestamp.isFinite {
            let age = date.timeIntervalSince1970 - timestamp
            if age >= -300 { result.weatherAgeMinutes = max(0, age / 60) }
        }
        let available = !["unknown", "unavailable", ""].contains(state)
        let recent = result.weatherAgeMinutes.map { $0 <= block.number("maxWeatherAge", 120) } ?? false
        if available && recent {
            if let cloud = states[entity + "#cloud_coverage"].flatMap(Double.init), cloud.isFinite, (0...100).contains(cloud) {
                result.cloudCoverage = cloud
            } else if let cloud = conditionCloudCoverage(state) {
                result.cloudCoverage = cloud; result.conditionBased = true
            }
        }
        result.weatherCurrent = result.cloudCoverage != nil
        if result.weatherCurrent {
            result.summary = result.conditionBased ? "Schätzung aus Sonnenstand und Wetterzustand." : "Schätzung aus Sonnenstand und Bewölkung."
        } else if block.text("weatherFallback", "Keine Ausgabe") == "Nur Sonnenstand" {
            result.summary = "Wetterdaten fehlen oder sind veraltet · nur Sonnenstand."
        } else {
            if available && !recent { result.summary = "Wetterdaten sind veraltet oder ohne Zeitstempel · Ausgabe pausiert." }
            return result
        }
        // Explicit heuristic: astronomical twilight −6° to high sun 45°, attenuated by clouds.
        // No claim of lux accuracy; clouds, shade, windows and room geometry cannot be measured here.
        let clear = min(1, max(0, (elevation + 6) / 51))
        let cloud = (result.cloudCoverage ?? 0) / 100
        let index = 100 * clear * (1 - 0.75 * pow(cloud, 3))
        result.daylightPercent = index
        result.targetBrightness = mappedBrightness(index, block: block)
        return result
    }

    public static func mappedBrightness(_ index: Double, block: Block) -> Double {
        let x = [block.number("darkIndex", 10), block.number("mediumIndex", 50), block.number("brightIndex", 90)]
        let y = [block.number("darkBrightness", 70), block.number("mediumBrightness", 40), block.number("brightBrightness", 0)]
        if index <= x[0] { return y[0] }
        if index >= x[2] { return y[2] }
        let i = index <= x[1] ? 0 : 1
        return y[i] + (y[i + 1] - y[i]) * (index - x[i]) / (x[i + 1] - x[i])
    }

    private static func conditionCloudCoverage(_ condition: String) -> Double? {
        switch condition {
        case "sunny", "clear-night": 0
        case "partlycloudy": 50
        case "cloudy", "fog", "pouring", "lightning", "lightning-rainy": 100
        case "rainy": 80
        case "snowy", "snowy-rainy", "hail": 90
        // Wind alone does not describe cloud cover.
        default: nil
        }
    }

    /// Approximate geometric solar elevation using NOAA's fractional-year equations, in UTC.
    public static func sunElevation(date: Date, latitude: Double, longitude: Double) -> Double {
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        let day = calendar.ordinality(of: .day, in: .year, for: date) ?? 1
        let days = calendar.range(of: .day, in: .year, for: date)?.count ?? 365
        let c = calendar.dateComponents([.hour, .minute, .second], from: date)
        let hours = Double(c.hour ?? 0) + Double(c.minute ?? 0) / 60 + Double(c.second ?? 0) / 3600
        let gamma = 2 * Double.pi / Double(days) * (Double(day - 1) + (hours - 12) / 24)
        let equation = 229.18 * (0.000075 + 0.001868 * cos(gamma) - 0.032077 * sin(gamma) - 0.014615 * cos(2 * gamma) - 0.040849 * sin(2 * gamma))
        let declination = 0.006918 - 0.399912 * cos(gamma) + 0.070257 * sin(gamma) - 0.006758 * cos(2 * gamma) + 0.000907 * sin(2 * gamma) - 0.002697 * cos(3 * gamma) + 0.00148 * sin(3 * gamma)
        let angle = (hours * 60 + equation + 4 * longitude) / 4 - 180
        let latitudeRadians = latitude * Double.pi / 180
        let sine = sin(latitudeRadians) * sin(declination) + cos(latitudeRadians) * cos(declination) * cos(angle * Double.pi / 180)
        return asin(min(1, max(-1, sine))) * 180 / Double.pi
    }
}
