# Runtime-Updates mit fertigen Images

Stand: 9. Dezember 2026. **Vorbereitet, noch nicht aktiviert.** Bei dieser Änderung wurden keine Images gebaut, keine Container gestartet und keine GitHub-Actions-Läufe ausgelöst. Die aktive Runtime-Konfiguration 0.21.1 enthält weiterhin kein `image`-Feld. Sie verweist deshalb nicht auf ein noch fehlendes Image.

## Ziel

Home Assistant soll ein bereits geprüftes Image herunterladen und starten, statt die Swift-Engine auf dem HA-Gerät zu kompilieren. Ein gemeinsamer Versionsname enthält beide Plattformen:

| Home-Assistant-Architektur | Container-Plattform | Nativer GitHub-Runner |
| --- | --- | --- |
| amd64 | linux/amd64 | ubuntu-24.04 |
| aarch64 | linux/arm64 | ubuntu-24.04-arm |

Image-Repository: `ghcr.io/mapletreedevelopment/nodivra-runtime`. Der Tag entspricht exakt der Runtime-Version, beispielsweise `0.21.1`. Es gibt keinen veränderlichen `latest`-Tag für HA-Installationen. Supervisor wählt die Plattform selbst.

Die Kompilierung entfällt damit später auf dem HA-Gerät. Sicherung, Image-Download, Entpacken, Neustart und Verbindungsprüfung benötigen weiterhin Zeit. Eine konkrete Zeitersparnis wurde noch nicht gemessen. Die Automationsengine, Datenverzeichnisse, Optionen, Ports und Wiederanlaufregeln werden durch diese Vorbereitung nicht verändert. Der separate Dashboard-Webdienst bleibt unverändert.

## Vorbereitete Dateien

| Im Nodivra-Projekt | Im öffentlichen Runtime-Repository |
| --- | --- |
| Runtime/ci/runtime-images.yml | .github/workflows/runtime-images.yml |
| Runtime/ci/verify-runtime-image.yml | .github/workflows/verify-runtime-image.yml |
| Runtime/ci/runtime_images.py | scripts/runtime_images.py |
| Runtime/tests/test_runtime_images.py | tests/test_runtime_images.py |
| Documentation/PREBUILT-RUNTIME-IMAGES.md | docs/PREBUILT-RUNTIME-IMAGES.md |

Beide neuen Workflows starten ausschließlich manuell. Der Build-Workflow verlangt zusätzlich `allow_builds: true`; die Voreinstellung ist `false`. Pushes lösen diese Workflows nicht aus. Die bisherige Linux-CI bleibt bestehen. Der Commit dieser Vorbereitung enthält `[skip ci]`, damit auch sie nicht startet.

## Ablauf bei einer später ausdrücklich freigegebenen Veröffentlichung

1. **Quellen vorbereiten.** Für neue Versionen die geprüften Quellen zunächst auf `runtime-release` bereitstellen. `nodivra_runtime/config.yaml` und `server/server.py` müssen dieselbe Version enthalten. Die neue Version noch nicht auf dem HA-Installationszweig `pegasus` anbieten. Für die erstmalige Bereitstellung der unveränderten 0.21.1 kann direkt deren geprüfter Quellstand auf `pegasus` verwendet werden, nachdem diese CI-Dateien dort vorhanden sind.
2. **Exakten Stand wählen.** Im Workflow „Runtime release images (manual)“ den Workflow-Zweig `pegasus`, den Quellzweig, dessen vollständige 40-stellige Commit-SHA und die Version angeben. `allow_builds` nur nach Build-Freigabe einschalten. Ein inzwischen veränderter Quellzweig führt vor dem Build zum Abbruch.
3. **Beide Architekturen bauen und testen.** Jeder native Runner baut sein Image einmal und führt die Python-Integrationstests mit genau dessen kompilierter Engine aus. Die Renderer-Lokalisierung wird ebenfalls geprüft. Erst danach wird das getestete Image unter einem eindeutigen Kandidatentag hochgeladen. Architekturgetrennte BuildKit-Caches vermeiden wiederholtes Laden und Erstellen unveränderter Schichten bei späteren Builds.
4. **Gemeinsame Version veröffentlichen.** Nur wenn beide Jobs erfolgreich waren und Version, Quell-SHA sowie Kontext-Prüfsumme übereinstimmen, wird aus ihren unveränderlichen Digests ein Multiarch-Manifest erstellt. Ein bereits vorhandener Versionstag wird vom Workflow abgelehnt. Authentifizierungsfehler, Zeitüberschreitungen oder Registry-Störungen gelten nicht als „Tag fehlt“.
5. **Öffentlichen Zugriff prüfen.** Beide Plattformen werden ohne Registry-Anmeldung heruntergeladen. Zusätzlich prüft das Hilfsskript die Manifest-Digests und die Plattform-, Versions-, Quell- und Kontextinformationen der Images. Erst dann entsteht das Aktivierungsartefakt.
6. **Aktivierung gesondert übernehmen.** Das Artefakt enthält `image-release.json`, `config.yaml.before`, `config.yaml.prebuilt` und `activation.patch`. Es verändert keine Repository-Datei und keine HA-Installation selbst. Vor Übernahme Quellstand, Versionsnummer, Testergebnisse und beide Plattformen prüfen. Den folgenden Eintrag erst danach in die kanonische Runtime-Konfiguration und den öffentlichen Installationszweig übernehmen:

   ```yaml
   image: "ghcr.io/mapletreedevelopment/nodivra-runtime"
   ```

   **Keinen Tag an diese Zeile anhängen.** Supervisor verwendet das vorhandene `version`-Feld als Image-Tag. Bei späteren Releases müssen die geprüften Images bereits öffentlich verfügbar sein, bevor die neue `version` auf `pegasus` erscheint. Nur die geprüften Quellen mit der Aktivierungsänderung übernehmen; keine zusätzlichen ungetesteten Engine-Änderungen in diese Freigabe aufnehmen.

Die veröffentlichten Images tragen `org.opencontainers.image.source`, `org.opencontainers.image.revision`, `org.opencontainers.image.version` und `org.nodivra.context-sha256`. Der Kontext umfasst Dockerfile, Engine und Server. Dadurch lässt sich ein Image seinem überprüften Quellstand zuordnen. Das Aktivierungsartefakt sollte zusätzlich als dauerhafter Release-Nachweis aufbewahrt werden; Actions-Artefakte laufen nach 90 Tagen ab.

## Erste Veröffentlichung auf GHCR

GitHub legt neue Container-Pakete zunächst privat an. Der Build-Workflow benötigt nur den kurzlebigen `GITHUB_TOKEN` mit `packages: write`, keine im Quellcode gespeicherten Zugangsdaten. Die Organisation muss diese Paketveröffentlichung erlauben. Bei einem bereits vorhandenen Paket gegebenenfalls dem Runtime-Repository Actions-Zugriff erteilen.

Nach dem ersten Push das Paket `nodivra-runtime` in den GitHub-Paketeinstellungen öffentlich stellen. Falls die anonymen Prüfungen im Build-Workflow wegen der anfänglichen privaten Sichtbarkeit fehlschlagen, **nicht erneut bauen und keinen vorhandenen Versionstag überschreiben**. Nach der Sichtbarkeitsänderung stattdessen „Verify published runtime images (no build)“ manuell mit derselben Version und Quell-SHA starten. Dieser Workflow hat keine Schreibrechte für Pakete, baut nichts und liefert nach erfolgreicher Prüfung das Aktivierungsartefakt.

Solange die anonymen Prüfungen nicht erfolgreich sind, bleibt die aktive HA-Konfiguration unverändert. Home Assistant soll für öffentliche Nodivra-Images keinen GitHub-Token benötigen.

## Fehlgeschlagene Releases und Rückkehr

- Scheitert eine Architektur oder ihr Test, wird kein gemeinsamer Versionstag veröffentlicht. Ein erfolgreicher Kandidat allein genügt nicht.
- Ein veröffentlichter Versionstag wird nicht wiederverwendet. Fehlerhafte Images erhalten eine neue Versionsnummer. Der Workflow verhindert Überschreiben innerhalb dieses Veröffentlichungswegs; Paketadministratoren dürfen Tags ebenfalls nicht manuell ersetzen.
- Frühere freigegebene Versionstags samt beiden Plattformen aufbewahren. Kandidaten erst entfernen, wenn das zugehörige Release vollständig geprüft ist und seine Images erhalten bleiben.
- Vor einem HA-Update weiterhin eine vollständige Sicherung erstellen. Eine Rückkehr kann je nach Datenformat die Wiederherstellung dieser Sicherung benötigen; ein vorhandenes altes Image allein garantiert keine Datenkompatibilität.
- Nach Aktivierung von `image` gibt es keinen stillen Ersatz durch eine lokale Kompilierung bei Registry- oder Downloadfehlern. Erst das Downloadproblem beheben beziehungsweise auf eine geprüfte frühere Version zurückgehen.
- Ältere Quellcode-Releases ohne `image` können bei Neuinstallation oder Wiederherstellung weiterhin lokal kompilieren. Der Quellcode samt Dockerfile bleibt verfügbar; dieser manuelle Entwicklungsweg ist von der normalen Image-Installation getrennt.

## Prüfstand dieser Vorbereitung

Offline-Tests prüfen Versions- und Quellenabgleich, beide Architekturen, unvollständige und widersprüchliche Releases, Image-Metadaten, Digest-Prüfung, anonyme Prüfung ohne Umgebungszugangsdaten, das Ablehnen vorhandener Tags und die unveränderte aktive Konfiguration. YAML und Shell-Blöcke werden auf Syntax geprüft. Diese Prüfungen benötigen weder Docker noch Swift-Kompilierung oder Zugriff auf Home Assistant.

Noch ausstehend und erst nach Build-Freigabe möglich: tatsächlicher Build und Engine-Integrationstests auf beiden Linux-Architekturen, GHCR-Veröffentlichung und anonymer Download sowie anschließender Update-Test auf Home Assistant. Die Vorbereitung behauptet nicht, dass bereits fertige Images vorhanden oder auf Hardware getestet sind.

## Referenzen

- [Home Assistant: App-Konfiguration und image](https://contributors.home-assistant.io/apps/reference/configuration/)
- [Home Assistant: Apps und Images veröffentlichen](https://contributors.home-assistant.io/apps/guides/publishing/)
- [GitHub: Container Registry und öffentliche Pakete](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
- [Docker: Multi-Plattform-Images mit GitHub Actions](https://docs.docker.com/build/ci/github-actions/multi-platform/)
