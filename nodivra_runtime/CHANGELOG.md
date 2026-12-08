# 0.21.1

### Kompatibilität / Breaking Changes

- Keine bestehenden Bausteinversionen, Versätze oder Verbindungen werden automatisch ersetzt. Hell/Dunkel ohne Versatz und die veröffentlichte astronomische Uhr behalten ihr Verhalten. Keine erforderliche Graph-Migration in dieser Version.
- Korrektur: Sonnenbedingungen mit Versatz wurden bereits in Runtime 0.19.0 und 0.21.0 abgewiesen. Die Meldung „Runtime 0.1 … ohne Versatz“ stammte auch aus der lokalen App-Prüfung. Solche Entwürfe benötigen zusätzlich die korrigierte Mac-App; ein Runtime-Update allein hebt deren alte Übertragungssperre nicht auf.
- Sonnenversätze werden über die lesende Home-Assistant-Schnittstelle test_condition ausgewertet (Administratorberechtigung erforderlich). Kein Entfernen oder stilles Ignorieren gespeicherter Offsets. Abgleich ungefähr jede Sekunde; ohne gültige Antwort bleibt der betroffene Zweig unbekannt. Andere Zweige werden nicht wegen dieses Eingangs beim Wiederanlauf blockiert. Bestehende Regeln für andere Eingänge und unbestätigte Aktionen bleiben erhalten.
- Die Validierung liefert zusätzliche, nicht blockierende Hinweise. Bei verfügbaren neueren Bausteinversionen bleibt die gespeicherte Version ausführbar. Echte Validierungsfehler beim Wiederanlauf werden mit Ursache angezeigt und protokolliert.
- Nur Quellcode veröffentlicht, keine Builds gestartet. Python-Transporttests und Swift-Syntaxprüfung; kompilierte Swift-Tests sowie Prüfung mit der echten HA-Installation stehen aus.

# 0.21.0

- Neuer Baustein Tageslicht-Schätzung: Sonnenstand aus Koordinaten und Zeit plus Bewölkung oder Wetterzustand einer vorhandenen HA-Wetterentität. Liefert einen relativen Tageslichtindex und zugeordnete Lampenhelligkeit, keinen gemessenen Lux-Wert.
- Drei einstellbare Zuordnungspunkte, Änderungsgrenze und Intervall. Q zeigt aktuelle Wetterdaten, AQ liefert Lampenprozent. Freigabe, Datenlücken und Wiederanlauf warten vor der nächsten Ausgabe ein volles Intervall.
- Wetteralter wird anhand der HA-Zeitstempel geprüft. Fehlende/veraltete Daten pausieren die Ausgabe oder verwenden ausdrücklich nur den Sonnenstand. Verwendete Wetterentitäten werden zusätzlich gezielt lesend abgeglichen; keine neue Wetter-Cloud-Anbindung.
- Bestehende Katalogdefinitionen, Graphen und Verbindungen bleiben erhalten. Nur die neuen Wetterabhängigkeiten sind beim Wiederanlauf optional; anderweitig benötigte Eingänge bleiben erforderlich.
- Veröffentlichung des Quellcodes ohne App-, Engine-, Container- oder CI-Build. Acht Python-Transporttests und Syntaxprüfungen bestanden. Swift-Funktionstests vorbereitet; Ausführung und UI-Prüfung stehen aus.

# 0.20.1

- Sollwertregler: Regelrichtung als „Nur erhöhen“, „Nur reduzieren“ oder „Beide Richtungen“ auswählbar. Die Begrenzung gilt für die Stellgröße; ein ausdrückliches Rücksetzen bleibt möglich.
- Gesperrte Gegenrichtung hält den Ausgang und erscheint als Diagnosehinweis. Toleranz, Wartezeit und Ausgangsgrenzen bleiben wirksam.
- Katalogversion 2 ergänzt die Auswahl. Version 1 bleibt unverändert verfügbar und behält die bisherige Regelung in beide Richtungen.
- Quellcode-Veröffentlichung ohne Build. Syntax und Übersetzungsdateien geprüft; neue Funktions-, Kompatibilitäts- und Engine-Tests vorbereitet, aber auf Wunsch noch nicht ausgeführt.

# 0.20.0

- Neuer universeller Sollwertregler: fester oder verknüpfter Sollwert, Toleranz, Schrittweite, Wartezeit, Wirkungsrichtung, Startwert und Ausgangsgrenzen.
- Freigabe und Rücksetzen über eigene Anschlüsse. Fehlende Messwerte erzeugen keine neuen Stellwerte; Neustart und Zeitlücken lösen keine Nachholserie aus.
- Q meldet den erreichten Sollwert, AQ liefert die Stellgröße. Diagnose unterscheidet Freigabe, fehlende Eingänge, Regelung und Stellgrenze.
- Bestehende Bausteinversionen und gespeicherte Automationen bleiben unverändert.
- Quellcode-Veröffentlichung ohne Build auf ausdrücklichen Wunsch. Syntaxprüfung erfolgt; neue Swift- und Engine-Integrationstests sind vorbereitet, aber noch nicht ausgeführt. Vor Produktiveinsatz Build und Funktionstest nachholen.

# 0.19.0

- Authentifizierter dynamischer Bausteinkatalog für die Mac-App ab 0.35.9. Feste PLC-Funktionen liefern Anschlüsse, Einstellungen und Grenzen als Daten.
- Neue Bausteine erhalten eine versionierte Beschreibung im gespeicherten Programm. Bestehende Programme, Positionen, Verbindungen und Wiederanlaufregeln bleiben unverändert.
- Programmprotokoll 6 für Katalogbausteine; ältere Programmfassungen bleiben ausführbar. Unbekannte oder veränderte Definitionen werden vor der Ausführung abgelehnt.
- Keine heruntergeladenen Skripte. Lokale Simulation nur für lokal unterstützte Definitionen. Keine Änderung am Dashboard-Webdienst 0.6.1.

# 0.18.1

- Gemeinsames Modul-Logo und ruhigere Navigation im Stil der Mac-App.
- Kompakte Listen, klarere Typografie und abgestimmte helle/dunkle Oberflächen.
- Flache Standardkarten im gemeinsamen Dashboard-Renderer. Eigene Kartenstile und Effekte bleiben erhalten.
- Keine Änderung an Automationen, APIs, Berechtigungen oder gespeicherten Daten.

# 0.18.0

- Direkte Modbus-Anbindung, Netzwerksuche, SunSpec und Geräteprofile entfernt. Vorhandene Home-Assistant-Entitäten dienen als Ein- und Ausgänge.
- Alte direkte Modbus-Eingänge werden mit einem Hinweis zur Auswahl einer HA-Entität abgelehnt. Bestehende Automationen und HA-Integrationen bleiben erhalten.

## 0.17.1

- Lesender Erkennungs-Ersatzweg für Coils, diskrete Eingänge und Input-Register, wenn Identifikation/Holding-Register keine gültige Antwort liefern.
- Fünf Sekunden Verbindungswartezeit im PLC-Ersatzweg; erkannte Wartezeit wird beim Einrichten übernommen. Geräteprofile unterstützen `connectionDelay` (0–10 Sekunden).
- Erreichbare TCP-Hosts werden getrennt von bestätigten Modbus-Geräten gemeldet (Anzeige ab Mac-App 0.29.1).
- Keine Herstellerzuordnung allein anhand einer Coil-Adresse; keine Schreibaktionen.

## 0.17.0

- Ein-Klick-Suche: lokale private IPv4-Netze über Home Assistant erkennen; Modbus-Unit-IDs 1–247 sowie 0 und 255 automatisch prüfen.
- Manuelle Suche weiterhin verfügbar; Fortschritt, erkannte Netze und Abbruch.
- Gateway-Meldungen „Ziel nicht erreichbar“ gelten nicht als gefundenes Gerät.
- Pro Host sequenzielle Leseanfragen, maximal vier Hosts gleichzeitig. Keine Schreibzugriffe.
- Benötigt Mac-App 0.29.0 für die automatische Suche. Supervisor-Infozugriff mit Standardrolle zur Netzerkennung.

## 0.16.0

- Lesende Modbus-TCP-Suche, Geräteidentifikation und SunSpec-Modellerkennung.
- Importierbare JSON-Geräteprofile und gemeinsame Datenpunkte für digitale/analoge Automationseingänge.
- Live-Messwerte mit Qualität; bei veralteten oder fehlenden Eingängen pausiert die betroffene Automation.
- Konfiguration bleibt in modbus.sqlite gespeichert. Kein automatischer Netzwerkscan und keine Modbus-Schreibaktionen.

## 0.15.0

- Freie Inhaltspositionen, Sichtbarkeit, Ausrichtung und Schriftgröße je Geräteansicht.
- Gestaltbare Rahmen und Flächen, Linien/Trenner, Abstandselemente und Gruppen zum gemeinsamen Verschieben.
- Gruppen und Inhaltslayout werden zentral gespeichert und mit der gemeinsamen Darstellung wiedergegeben.

## 0.14.0

- Gemeinsame, palettenabhängige SVG-Symbole und dezente Wetter-/Zustandsanimationen.
- Einstellbare Symbole, Farben, Tempo und bis zu acht Zustands-/Schwellenwertregeln pro Karte.
- Geräteklassen, Einheiten und lesbare Zustände für Wertkarten. Unbekannte Werte bleiben ohne aktive Effekte.
- Versionsgebundene Update-Auswahl: zuvor aktive Automationen mit bestätigten Zuständen fortsetzen oder deaktiviert lassen.
- Alle oder ausgewählte Automationen gemeinsam aktivieren; Einzelprüfungen und Fehler bleiben sichtbar.

## 0.13.0

- Logo je Seite ausblendbar; Navigationsschalter bleibt rechts auf Höhe des Dashboard-Titels erreichbar.

- Gemeinsame Kartenstile für alle Komponenten: Dashboard-Vorgabe mit optionalen individuellen Abweichungen. Standard, Minimal, Kompakt und Detail.
- Wetter- und Wertkarten nutzen identische Typografie und Abstände. Bestehende Darstellungen bleiben erhalten.

## 0.12.1

- Gemeinsames Logo entspricht der Mac-App: flaches Haus neben Nodivra, Untertitel darunter.

## 0.12.0

- Dashboard-Oberfläche ausschließlich in der separaten App „Nodivra Dashboards“. Gemeinsame Daten bleiben erhalten.

- Wetterkarten mit aktuellen Wetterdaten, Einheiten und klaren Verfügbarkeitszuständen.
- Drei Darstellungen: Minimal, Kompakt und Detail; benötigt Nodivra Dashboards 0.3.0.

## 0.11.0

- Vier auswählbare Dashboard-Designs: Schiefer, Wolke, Sand und Nacht, jeweils mit Hell-/Dunkel-Darstellung.
- Dashboard-Szenen und Raumklima mit festen Zielen und Temperaturgrenzen.
- Frische Runtime-Zahlenwerte als Helligkeit beim Einschalten verwenden.
- Gemeinsame Darstellung mit Hintergrundbildern, leichter Typografie, Datum und Uhrzeit.
- Alte Dashboard-Entwürfe bleiben kompatibel.

# 0.10.0

- Unterstützt die separate HA-App „Nodivra Dashboards“ mit eigenem Webdienst.
- Begrenzte Display-API nur für veröffentlichte Dashboards, Werte, Kameras und deren Bedienaktionen.
- Eigener abgeleiteter Verbindungsschlüssel; kein Zugriff auf Automationen, Entwürfe oder Veröffentlichung.
- Einrichtung der Dashboard-Verbindung aus der Mac-App ohne Abtippen von Schlüsseln.
- Gemeinsame Speicherung und bestehende Wiederanlaufregeln bleiben erhalten. Die integrierte Dashboard-Ansicht bleibt erreichbar.
- Die gemeinsame Runtime erscheint als „Nodivra Automationen“ in der HA-Seitenleiste.

# 0.9.2

- Korrigiert den direkten Dashboard-Einstieg über Home Assistant Ingress: kein doppelter Schrägstrich im Einstiegspfad.

# 0.9.1

- Home-Assistant-Seitenleiste: „Nodivra Dashboards“ öffnet die Dashboard-Auswahl direkt.
- Feste Navigation für Dashboards, Automationen und Runtime; Dashboard-Seiten stehen links.
- Komponenten ohne generische Typüberschriften und Editor-Symbole; eigene Titel bleiben erhalten.
- Kamera zeigt „Live“ erst nach Bildempfang und blendet defekte Bilder aus.
- Kompakte Navigation auf Smartphones. Bestehende Entwürfe, Automationen und Zugangsschlüssel bleiben erhalten.

# 0.9.0

- Eigenständige Dashboards mit Seiten, gemeinsamen Designvorgaben und derselben Darstellung wie die Mac-Vorschau.
- Getrennter Dokumentenspeicher: Entwürfe sichern, ausdrücklich veröffentlichen, Veröffentlichung zurücknehmen und Versionen als Entwurf wiederherstellen.
- Revisionsprüfung für mehrere Macs, idempotente Änderungsaufträge und automatische Datenbanksicherungen vor Dokumentänderungen.
- Licht/Schalter, Werte, Text, Bilder, Kameras und Livegraphen. Livegraphen enthalten bis zu 120 Messpunkte seit dem Öffnen; keine Recorder-Historie.
- Kamera-MJPEG und Einzelbilder über authentifiziertes Ingress. Keine Kamera- oder HA-Zugangsschlüssel im Browser. Höchstens vier parallele Kameraverbindungen.
- Abschaltbare Diagrammanimation und Status-Effekte; respektiert „Bewegung reduzieren“. Ausgeblendete Kameras pausieren.
- Zugriff auf Dashboards in dieser Version mit HA-Administratorkonto. Separate Tablet-Anmeldung, Ton, HLS/WebRTC und weitere Steuerelemente folgen später.
- Ein beschädigter oder nicht lesbarer Dashboard-Speicher blockiert den Start der Automations-Runtime nicht; die Originaldatei bleibt erhalten.
- Bestehende Automationsdaten und Wiederanlaufregeln bleiben erhalten. Ein Runtime-Update startet den Dienst wie üblich neu; vorher über den Updateassistenten sichern.

# 0.8.0

- Live-Diagnose für Logikeingänge: Ein/Aus, unbekannte Werte, fehlende und neutral unbeschaltete Eingänge, Negierung.
- Timerdiagnose mit übernommener Zeitvorgabe, vergangener Zeit, Restzeit und Reset-/Abbruchursache; mit Remanenz erhalten.
- Aktionsstatus unterscheidet gesendete, bestätigte, beobachtete und fehlgeschlagene Aufrufe. Eine HA-Bestätigung ist kein Nachweis des Gerätezustands.
- Blockbezogene Sende-/Fehlerereignisse für die Navigation aus dem Mac-Protokoll. Nodivra 0.17 zeigt die Details; bestehende Programme und Protokoll 5 bleiben kompatibel.

- Updatehinweis im Runtime-Dashboard vereinfacht: „Führe das Update aus, um die neusten Funktionen nutzen zu können.“

# 0.7.0

- „Neustart & Speicher“ je Automation: optionale Remanenz für Merker, Relais, Zähler, Funktionszustände, virtuelle Eingänge und laufende Timer.
- Optional automatisch fortsetzen nach Runtime-Neustart oder HA-Verbindungsabbruch; erst nach frischem Zustandsabgleich, im zuvor freigegebenen Modus. Standard bleibt deaktiviert.
- Timer behalten ihre Restzeit; Unterbrechungszeit wird nicht mitgezählt. Keine nachgeholten Eingangsflanken.
- Dauerhafte Sperre vor externen Aktionen schützt vor Wiederholung bei unklarer Bestätigung. Gespeicherter Zustand kann nach Prüfung zurückgesetzt werden.
- Einstellungen direkt im HA-Dashboard und in Nodivra 0.16. Ältere Mac-Apps bleiben für bisherige Funktionen kompatibel.
- Sicherung vor additiver Datenbankmigration und vor Änderungen an der Neustartregel. Neue Programmfassungen verwerfen alte Laufzustände und bleiben deaktiviert.

# 0.6.1

- „In Seitenleiste anzeigen“ wird ausschließlich in den von Home Assistant bereitgestellten App-Einstellungen konfiguriert: Einstellungen → Apps → Nodivra Runtime.
- Doppelten Schalter und zugehörigen Schreibendpunkt aus dem Runtime-Dashboard entfernt. Die bestehende HA-Seitenleisten-Einstellung bleibt erhalten.
- Dashboard, Automationsverwaltung und Zugangsschlüssel bleiben verfügbar. Keine Änderung am Ausführungsprotokoll oder Datenformat.

# 0.6.0

- Neues Dashboard direkt in Home Assistant: Runtime-/HA-Version, Verbindung, Engine-Status und Übersicht gespeicherter Nodivra-Automationen.
- Suche, Statusfilter und Sortierung; Erstellungsdatum, letzte Änderung und letzte bestätigte Ausführung. Aktivierung und Beobachtung werden separat ausgewiesen.
- Automationen direkt aktivieren, beobachten und deaktivieren. Gleichzeitige Änderungen aus der Mac-App oder einem zweiten Fenster werden erkannt.
- „In Seitenleiste anzeigen“ bindet das Dashboard in die Home-Assistant-Seitenleiste ein.
- Zugangsschlüssel weiterhin unter „Zugang & Einstellungen“ erzeugen und verwalten. Bestehende Schlüssel bleiben erhalten.
- Zeitangaben bleiben nach Neustarts und Protokollkürzungen erhalten. Bei älteren Programmen wird ein unbekanntes Erstellungsdatum als nicht erfasst angezeigt.
- Additive Datenbankerweiterung mit vorheriger Sicherung. Protokoll 5 bleibt unverändert; die vorhandene Mac-App 0.15.1 ist kompatibel. Programme bleiben nach dem Update pausiert.

# 0.5.0

- Verknüpfbare Aktionsparameter: Zahlen, Ein/Aus, Texte, Listen und Objekte, einschließlich verschachtelter Felder und Ziele.
- Ein/Aus-Folgeaktionen übernehmen geänderte Parameter während Ein. Bei Aus bleiben Wertänderungen ohne Geräteaktion.
- Ausschalten verwendet das tatsächlich eingeschaltete Ziel, auch wenn die Zielauswahl inzwischen geändert wurde. Neue Ziele gelten beim nächsten Einschalten.
- Wertauswahl um Ganzzahlen, Ein/Aus, Text, Listen und Objekte erweitert.
- Verknüpfte Wartezeiten werden bei Start übernommen. Typen, Wertebereiche und fehlende Verbindungen werden geprüft.
- Protokoll 5; ältere Programme bleiben kompatibel. Neue Parameterprogramme benötigen diese Version. Bestehende Programme bleiben nach Runtime-Neustart pausiert.

# 0.4.0

- Wertauswahl mit 2–8 unabhängigen Bedingungen, konfigurierbaren Zeit-/Zahlenwerten und Standardwert. Kleinere Eingangsnummer hat Vorrang; unbekannte höher priorisierte Bedingungen werden nicht als Aus behandelt.
- Variabler Eingang T für Ein-/Ausschaltverzögerung und Zeitimpuls. Zeitwert in Sekunden, auch über AM-Merker/Kontakte. Übernahme beim Beginn der Laufzeit, laufende Zeiten bleiben unverändert. R bricht weiterhin ab.
- Ungültiges T beim Start pausiert das Programm mit einer verständlichen Meldung. Bereich: 0,1 Sekunden bis 24 Stunden.
- Protokoll 4 / Graphformat 5 für diese Funktionen, frühere Programme bleiben unterstützt. Benötigt Nodivra 0.14. Nach dem Runtime-Neustart bleiben Programme zur Prüfung pausiert.

# 0.3.0

- 40 neue Grund-/Sonderfunktionen: Zeit-, Kalender-, Zähl-, Speicher-, Analog- und Reglerbausteine sowie Anlaufimpuls, Entprellung und Begrenzung.
- Logik mit bis zu acht Eingängen und fünf Q-Abgängen; getrennte digitale und analoge Zählerausgänge.
- Zusätzliche Reset-Pins und wählbarer S/R-Vorrang. Gleiches Verhalten in Simulation und Runtime.
- Live-Snapshots mit Zahlenwerten und verbleibenden Zeiten der neuen Zeitbausteine.
- Protokoll 3 / Graphformat 4; ältere Programme bleiben unterstützt. Neue Blöcke benötigen Nodivra 0.13.
- Programme bleiben nach dem Update pausiert. Timer und Merker sind noch nicht remanent.
- Erweiterung des Software-Funktionsumfangs; keine vollständige LOGO!-Hardware- oder Dateiformat-Nachbildung.

# 0.2.0

- SPS-Programme mit digitalen und analogen Ein-/Ausgängen.
- M/AM-Merker und Kontakte mit definiertem Zyklusverhalten.
- Virtuelle Eingänge pro Programm über die App bedienbar.
- Analoge Entitätsattribute, Zahlenvergleich und Zahlenwerte in der Live-Ansicht.
- Bestehende Programme im Protokoll 1 bleiben unterstützt. Neue SPS-Programme verwenden Protokoll 2.
- Nach einem Neustart bleiben Programme pausiert. Merker sind noch nicht remanent.

# Änderungen

## 0.1.1

- Neue Runtime-Konfiguration direkt in Home Assistant über „Weboberfläche öffnen“.
- Sichere Zugangsschlüssel mit einem Klick erzeugen, kopieren und speichern.
- Die Einrichtung bleibt bei leerem oder zu kurzem Schlüssel erreichbar; die externe API bleibt gesperrt.
- Bestehende Schlüssel werden nur nach ausdrücklicher Bestätigung ersetzt.
- Gleiche Blocklogik und API wie 0.1.0. Laufende Programme bleiben nach einem Neustart pausiert.

## 0.1.0

- Erste Runtime mit Blockengine, Simulation, geschützter API, Übertragung und Versionssicherungen.
