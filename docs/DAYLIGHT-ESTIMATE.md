# Tageslicht-Schätzung

Runtime 0.21.0 · Katalog `plc.daylightEstimate`, Version 1.

Der Baustein kombiniert den berechneten Sonnenstand mit einer vorhandenen Home-Assistant-Wetterentität. Er liefert eine **geschätzte relative Außenhelligkeit (Index 0–100)** und daraus eine frei einstellbare **Lampenhelligkeit (0–100 %)**. Er misst weder Lux noch Lumen und ersetzt keinen Sensor für eine geschlossene Raumhelligkeitsregelung.

## Einrichtung in der App

1. Unter **Bausteine → Regelung → Tageslicht-Schätzung** hinzufügen. Alternativ **Beispiele → Tageslicht-Schätzung** öffnen; dieses Beispiel verwendet einen virtuellen Ausgang und erfundene Wetterdaten in der lokalen Simulation.
2. Einen Standort aus einer HA-Zone (auch `zone.home`) übernehmen oder Standortname, Breitengrad und Längengrad manuell eintragen. Koordinaten werden im Programm gespeichert; spätere Änderungen an einer HA-Zone werden nicht unbemerkt übernommen.
3. Eine `weather.*`-Entität **für denselben Ort** auswählen. Die Standortwahl stellt den Wetteranbieter nicht um. Die App richtet keine neue Wetterintegration ein und benötigt keine zusätzlichen API-Schlüssel.
4. Dunkel, Mittel und Hell einstellen. Beispiel:

| Geschätzter Tageslichtindex | Lampenhelligkeit |
| --- | --- |
| 10 (dunkel) | 70 % |
| 50 (mittel) | 40 % |
| 90 (hell) | 0 % |

Zwischen den Punkten wird linear interpoliert, außerhalb gilt der jeweilige Randwert. Die Indexpunkte müssen aufsteigend sein. Lampenwerte dürfen frei gewählt werden, auch in umgekehrter Richtung. Index und Lampenprozent sind verschiedene Größen.

5. **AQ** direkt mit einem **analogen Ausgang** verbinden und dort ein dimmbares HA-Licht auswählen. 0 % schaltet aus. **Q** meldet, dass geeignete aktuelle Wetterdaten verwendet werden; es ist kein Dunkelheitsschalter. **En** ist ohne Verbindung freigegeben und kann über einen digitalen Eingang begrenzt werden.
6. Intervall (Standard 60 s; mindestens 10 s) und maximale Änderung (Standard 100 Prozentpunkte) wählen. Kleine Schritte erlauben weiche Änderungen. Ein kleineres Intervall darf die bestehende Grenze von 30 Aktionen pro Minute je Automation nicht überschreiten, besonders bei mehreren Lampen.

Der interne Ausgang beginnt bei 0 %; die tatsächliche Lampenhelligkeit wird nicht eingelesen. Beim Start wird nichts geschaltet. Nach dem vollen Intervall sendet ein direkt angeschlossener Analogausgang die erste Vorgabe **auch dann, wenn sie 0 % ist**. Anschließend werden unveränderte Werte nicht erneut gesendet. Eine zwischengeschaltete Umrechnung oder ein Merker hat weiterhin seine bisherigen Start-/Änderungsregeln. Für die beschriebene Lampenzuordnung ist keine Umrechnung nötig.

## Datenquelle und Ausfälle

- Bevorzugt wird `cloud_coverage` (0–100 %). Fehlt ein gültiger Wert, wird ein bekannter Wetterzustand grob zugeordnet: sonnig/klar 0, teilweise bewölkt 50, Regen 80, Schnee/Hagel 90, bewölkt/Nebel/Starkregen/Gewitter 100 %. Wind allein beschreibt keine Bewölkung und bleibt unbekannt.
- Maßgeblich ist HA `last_reported`, ersatzweise `last_updated`. Das ist der Meldezeitpunkt in HA, **kein Nachweis des Messzeitpunkts des Wetteranbieters**. Empfang oder Wiederverbindung verjüngen die Daten nicht. Fehlende/ungültige Zeitstempel und mehr als fünf Minuten in der Zukunft liegende Meldungen gelten nicht als aktuell.
- Das maximale Alter beträgt standardmäßig 120 Minuten und ist von 15 bis 1440 Minuten einstellbar. Es sollte zur Aktualisierungsrate der HA-Integration passen.
- Zusätzlich zu `state_changed` liest die Runtime verwendete Wetterentitäten aktiver Programme etwa einmal pro Minute gezielt aus HA. So können unveränderte Zustände mit neuer Meldezeit erkannt werden. Die Abfragen laufen getrennt vom 100-ms-Automationszyklus; mehrere Programme teilen dieselbe Abfrage. Neuere WebSocket-Ereignisse haben Vorrang. Fehler lassen die bisherige Meldezeit weiter altern.
- Standard **Keine Ausgabe**: Bei unbrauchbaren Daten wird AQ unbekannt; es wird kein neuer Lampenbefehl erzeugt. Die Lampe bleibt physisch bei ihrem zuletzt gesetzten Zustand. Andere unabhängige Zweige bleiben ausführbar.
- Optional **Nur Sonnenstand**: Der Index wird ohne Wolkendämpfung berechnet. Q ist Aus und die Diagnose benennt den Ersatzbetrieb.
- Ohne En-Freigabe gibt es keine neue Ausgabe. Nach Freigabe, gültigen Wetterdaten oder Neustart wird erneut ein volles Intervall gewartet; es gibt keine Nachholserie. Erst dann wird die aktuelle Vorgabe wieder übernommen.
- Die spezifischen Wetterabhängigkeiten werden bei einem Wiederanlauf nicht als zwingend vorhandene Sensoreingänge behandelt. Wird dieselbe Entität zusätzlich von einem normalen Eingangsbaustein benötigt, bleibt dessen Anforderung erhalten. HA-Verbindungs-, Aktionsbestätigungs- und sonstige Wiederanlaufschutzregeln gelten weiterhin.

## Berechnung und Anzeige

Der geometrische Sonnenhöhenwinkel folgt den [NOAA-Näherungsformeln](https://www.gml.noaa.gov/grad/solcalc/solareqns.PDF), berechnet in UTC mit Schaltjahren. Die eigenständige Heuristik lautet:

`klar = clamp((Sonnenhöhe + 6°) / 51°, 0, 1)`

`Tageslichtindex = 100 × klar × (1 − 0,75 × (Bewölkung / 100)³)`

Bei reinem Sonnenstand wird keine Wolkendämpfung angewendet. Das ist eine nachvollziehbare Schätzung, kein kalibriertes physikalisches Beleuchtungsmodell. Geografische Abschattung, Fenster, Ausrichtung, Schneereflexion und künstliches Licht werden nicht erfasst. AQ nicht als Lux-Istwert mit dem Sollwertregler verbinden.

Der Inspektor zeigt eine Vorschau mit den letzten in der App abgeglichenen HA-Daten. Die Live-Diagnose zeigt die Daten der Runtime einschließlich Sonnenhöhe, Bewölkung, Index, Zielhelligkeit und Meldealter. Die Vorschau führt keine Aktion aus. In der lokalen Simulation lassen sich Datum/Uhrzeit, Bewölkung und Verfügbarkeit einstellen; **Wetterdaten aktualisieren** setzt ausschließlich den simulierten Meldezeitpunkt neu. Bei großem Zeitvorspulen kann die Simulation bewusst auf veraltete Wetterdaten wechseln.

Die Berechnung verwendet die Wettermerkmale der [Home-Assistant-Wetterentitäten](https://www.home-assistant.io/integrations/weather/). Es wird keine neue Verbindung zu einem Wetteranbieter hergestellt. Standort und Wetterwerte bleiben in App/HA/Runtime; der bereits gewählte HA-Wetteranbieter hat seine eigenen Datenflüsse.

## Kompatibilität und Prüfstand

Bestehende Bausteinkatalog-Versionen bleiben unverändert. Die App prüft vor der Übertragung, ob `plc.daylightEstimate:v1` vorhanden ist. Ältere Apps mit dynamischem Katalog können die generischen Felder anzeigen; die komfortable Zonenauswahl und lokale Simulation benötigen den neuen App-Quellstand.

Auf Wunsch wurden **keine Builds gestartet**. Acht Python-Tests für Zeitstempel, Ausfälle, gezielte Abfragen und konkurrierende Ereignisse wurden ausgeführt. Swift-Syntax und Übersetzungsdateien wurden geprüft. Swift-Funktions-, Simulations- und Kompatibilitätstests sind vorbereitet, aber nicht kompiliert/ausgeführt. Ein vollständiger Build, UI-Test und Funktionstest sind vor Produktiveinsatz noch erforderlich.
