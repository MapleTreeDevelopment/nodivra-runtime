# Sollwertregler · Runtime 0.20.1

Der Baustein `plc.setpoint`, Version 2, ist ein schrittweise arbeitender Regler für numerische Messwerte. Er vergleicht den gemessenen Istwert mit einem Sollwert und verändert eine separate Stellgröße. Es gibt keine feste Umrechnung zwischen Lux und Prozent.

## Anschlüsse

| Anschluss | Typ | Bedeutung |
|---|---|---|
| PV | Zahl | Istwert, zum Beispiel die Beleuchtungsstärke in lx |
| SP | Zahl | Optional bei Sollwertquelle „Fest“; bei „Eingang SP“ erforderlich |
| En | Ein/Aus | Freigabe; unverbunden bedeutet Aus |
| R | Ein/Aus | Setzt bei gültigen Eingängen den Ausgang auf den Startwert zurück |
| Q | Ein/Aus | Istwert liegt innerhalb der Sollwert-Toleranz |
| AQ | Zahl | Begrenzte Stellgröße, zum Beispiel Helligkeit in Prozent |

## Beispiel: Licht auf 300 lx regeln

Luxsensor → PV des Reglers → AQ → analoger Ausgang eines dimmbaren Lichts. En mit einem Schalter oder einer Bedingung verbinden. Beispielwerte: Sollwert 300 lx, Toleranz ±10 lx, Schrittweite 2 Prozentpunkte, Wartezeit 5 Sekunden, Ausgang 0–100 %, Startwert 0. Der Startwert wird konfiguriert; die vorhandene Lampenhelligkeit wird nicht automatisch übernommen. In der App ist der Beispielausgang virtuell und die Freigabe zunächst Aus. Erst der Nutzer ordnet die realen Entitäten zu.

Wenn der Sensor zu wenig Licht misst, wird die Stellgröße nach jeder Wartezeit um einen Schritt erhöht. Oberhalb der Toleranz wird sie reduziert. Innerhalb der Toleranz bleibt sie konstant. „Senkt den Istwert“ kehrt die Wirkrichtung um. Ein sensorbasierter Sollwert an SP erlaubt variable Ziele. Messwert und Sollwert müssen dieselbe Einheit verwenden; die Stellgröße hat eine eigene Einheit.

Die Wartezeit muss zur Aktualisierungsrate des Sensors und Reaktionszeit des Geräts passen. Es gibt keine Garantie, dass ein Licht den Sollwert erreichen kann: Bei einer Stellgrenze stoppt die weitere Erhöhung/Absenkung und die Diagnose zeigt den nicht erreichten Sollwert. Ein/Aus-Leuchten sind keine dimmbaren Stellglieder.

## Regelrichtung

Die Auswahl bezieht sich auf die Stellgröße AQ, beim dimmbaren Licht also auf dessen Helligkeit in Prozent:

| Auswahl | Verhalten |
|---|---|
| Beide Richtungen (Voreinstellung) | Helligkeit erhöhen, wenn es zu dunkel ist; reduzieren, wenn es zu hell ist. |
| Nur erhöhen | Automatisch ausschließlich heller stellen; bei zu viel Licht die aktuelle Helligkeit halten. |
| Nur reduzieren | Automatisch ausschließlich dunkler stellen; bei zu wenig Licht die aktuelle Helligkeit halten. |

Diese Beispiele setzen „Höhere Stellgröße: Erhöht den Istwert“ voraus. Bei umgekehrter physischer Wirkung bleibt die Auswahl ebenfalls auf AQ bezogen. Eine gesperrte Korrekturrichtung wird als Hinweis angezeigt, nicht als Fehler; Q meldet weiterhin nur die tatsächliche Zielerreichung. Toleranz, Schrittweite, Wartezeit und Grenzen gelten auch bei einseitiger Regelung. Ein ausdrücklicher Reset über R ist von dieser Richtungsbegrenzung ausgenommen.

Die gespeicherte Katalogversion 1 bleibt unverändert verfügbar und regelt weiterhin in beide Richtungen. Neue Bausteine verwenden Version 2. Beim Ändern der Regelrichtung eines alten Bausteins übernimmt die App gezielt dessen Version 2; Kennung, Parameter, Position und Verbindungen bleiben erhalten. Die Änderung ist rückgängig machbar. Eine Runtime ohne Version 2 nimmt die neue Einstellung nicht stillschweigend an.

## Ausführung und Speicherung

Der Ausgang wird frühestens nach einer vollständigen Wartezeit verändert, höchstens einmal je Intervall. Verzögerte Zyklen erzeugen keinen Nachholstoß. Ohne Freigabe bleibt die Stellgröße stehen; fehlende oder nichtnumerische Mess-/Sollwerte liefern einen unbekannten Ausgang und keine neuen Stellbefehle. Nach Wiederverfügbarkeit wird zunächst der gehaltene Wert übernommen und eine neue Wartezeit gestartet. R ist ein ausdrücklicher Rücksetzauftrag und kann einen Stellbefehl zum Startwert erzeugen.

Die bisherigen Bestätigungs-, Raten- und Wiederanlaufschutzmechanismen bleiben bestehen. Die Regelung bestätigt keine physische Zielerreichung eines Geräts: Q beruht ausschließlich auf PV. Checkpoints verwenden die vorhandenen Zustandsfelder und setzen nach einer Wiederaufnahme die Wartezeit neu an. Bestehende Katalogdefinitionen wurden nicht verändert.

## Prüfstand dieser Veröffentlichung

Diese Fassung wurde auf ausdrücklichen Nutzerwunsch ohne App-, Swift-, Container- oder CI-Build veröffentlicht. Swift-Syntax und Python-Testsyntax werden geprüft. Die neuen Tests in `PLCFunctionTests.swift` und `tests/test_setpoint_regulator.py` sind noch nicht ausgeführt. Vor dem Produktiveinsatz sind Build, Engine-Integrationstests und ein kontrollierter Funktionstest erforderlich. Der Veröffentlichungskommit enthält `[skip ci]`; keine Geräteaktionen wurden zum Test ausgeführt.
