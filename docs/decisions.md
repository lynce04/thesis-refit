# Entscheidungsprotokoll

Alle Entscheidungen für die Bachelorarbeit mit Begründung und den Zahlen dahinter.
Status: **fest** (entschieden), **vorläufig** (Arbeitsannahme, kann sich ändern), **offen** (noch nicht entschieden).

---

## E1 Thema und Umfang – fest
- Grundlage: genehmigtes Exposé „Edge-basierte Geräte- und Anomalieerkennung – Vergleich kompakter Deep-Learning-Modelle auf einem ESP32-S3".
- Zwei Aufgaben auf demselben Leistungssignal P(t): Eventerkennung (kurzes Fenster um einen Leistungssprung) und Profil-Anomalieerkennung (30–60-Minuten-Fenster, Minutenwerte).
- Verglichene Modelle für beide Aufgaben: LSTM, TCN, Tiny Transformer. Referenzverfahren: Laufzeitgrenze, gleitender Mittelwert / Z-Score.
- Training und Evaluation auf REFIT; eigene Messungen (5–7 Tage, Shelly Plug M Gen3) nur zur Kalibrierung und zum Praxistest, nicht zum Training.

## E2 Eventklassen: Lasttypen statt einzelner Geräte – fest
- Klassen: kurze Hochlast (z. B. Wasserkocher), Dauerlast (z. B. Monitor, Fernseher, Computer), Motorlast (z. B. Kühlschrank, Ventilator).
- Begründung: Der Praxistest nutzt Wasserkocher, Monitor und Ventilator. REFIT enthält Wasserkocher in vielen Häusern, aber kaum Monitore oder Ventilatoren als eigene Kanäle. Ein auf REFIT-Geräteklassen trainiertes Modell könnte die Testgeräte nicht erkennen. Lasttypen gibt es in beiden Datenquellen, und sie entsprechen dem Systemschaubild im Exposé.
- Bekannte Einschränkung: Kühl- und Gefriergeräte schalten zyklisch selbst, der Ventilator wird von Hand geschaltet. Gleicher Lasttyp, anderes zeitliches Verhalten. Wird in der Evaluation diskutiert (entfällt, falls E14 umgesetzt wird).
- Verworfene Alternative: Geräteklassen mit Nachtraining auf eigenen Daten (widerspricht „eigene Daten nicht zum Training").

## E3 Datensatzversion und Metadaten – fest
- REFIT, bereinigte Version (CLEAN_REFIT_081116), Dateien in data/raw/ (nicht in Git).
- Zuordnung Gerät ↔ Kanal ausschließlich aus CLEAN_READ_ME_081116.txt / MetaData_Tables.xlsx, inklusive der vermerkten Gerätewechsel (Datumsangaben in Klammern).
- Fakten aus der ReadMe, die die Vorverarbeitung betreffen:
  - `Issues` = 1, wenn die Summe der Gerätekanäle größer ist als der Gesamtverbrauch → verwerfen oder markieren.
  - Sensoren sind nicht synchron (Abfrage alle 6–8 s) → Sprung im Gesamtsignal und im Gerätekanal können in verschiedenen Zeilen liegen; die Labelzuordnung braucht ein Toleranzfenster.
  - Werte wurden nur bei Änderung erfasst; es gibt Ausfälle (vor allem Februar 2014).

## E4 Datenqualität Haus 1 – Befund
- ca. 6,96 Mio. Zeilen, 09.10.2013 bis 10.07.2015 (ca. 639 Tage).
- Messtakt unregelmäßig: Median 7 s, Mittelwert 7,9 s; häufige Abstände 1–3 s und 12–15 s (oft Paare, die zusammen ca. 14 s ergeben).
- 3.440 Lücken > 60 s; Median einer Lücke 66 s; insgesamt fehlen ca. 83 Tage (ca. 13 %). Größte Lücke: 24.01.2014 → 06.03.2014 (41,6 Tage), mehrere mehrtägige Ausfälle 2015.
- `Issues` = 1 in 58.183 Zeilen (ca. 0,8 %).
- Folgerung: Eine Zeile entspricht keiner festen Zeitspanne → Daten vor dem Fensterschneiden auf ein festes Zeitraster bringen; Fenster dürfen nicht über lange Ausfälle reichen.

## E5 Wert pro Rasterfach: letzter Wert – vorläufig
- `resample(...).last()` statt `.mean()`.
- Begründung: Ein Mittelwert in einem Fach mit Sprung erzeugt einen Wert, den es nie gab, und verschmiert den Sprung. Der letzte Wert erhält den Sprung scharf (verschoben um höchstens einen Rasterabstand).

## E6 Umgang mit Lücken – vorläufig
- Kurze Lücken (≤ 2 min): mit dem letzten Wert auffüllen (REFIT erfasst nur bei Änderung, der Wert ist also wahrscheinlich gleich geblieben).
- Längere Lücken: nicht auffüllen, Daten in zusammenhängende Abschnitte teilen.
- Offen: genaue Grenze; die aktuelle Übersicht nutzt `ffill(limit=...)`, das auch die ersten 2 min langer Ausfälle füllt.
- Bei Vergleichen gilt auf beiden Seiten dieselbe Regel: Sprünge über Lücken > 2 min zählen nicht.

## E7 Rastergröße – vorläufig: 8 s
- Test auf Haus 1 mit 2-Minuten-Füllgrenze und Sprungschwelle 100 W (src/inspect_resampling.py, src/inspect_events_per_grid.py):

| Raster | Punkte | Aufgefüllt (erfunden) | Weiter leer (lange Ausfälle) | Sprünge ≥ 100 W | Verlust ggü. Original |
|---|---|---|---|---|---|
| Original | 6.960.008 Zeilen | – | – | 188.939 | – |
| 6 s | 9.200.904 | 25,5 % | 12,5 % | 182.862 | 3,2 % |
| 8 s | 6.900.678 | 15,1 % | 12,5 % | 172.843 | 8,5 % |
| 10 s | 5.520.543 | 8,9 % | 12,5 % | 162.998 | 13,7 % |
| 15 s | 3.680.362 | 0,5 % | 12,5 % | 144.415 | 23,6 % |

- Zielkonflikt: Größeres Raster → weniger aufgefüllte Werte, aber deutlich mehr verlorene Sprünge.
- Die beiden Fehlerarten wiegen unterschiedlich schwer: Aufgefüllte Werte wiederholen meist nur den letzten Wert (REFIT erfasst nur bei Änderung), verlorene Sprünge sind echter Informationsverlust. Das spricht für ein kleineres Raster.
- Fenstergrößen sind bei allen Rastern klein (z. B. 2 min = 20 Punkte bei 6 s, 15 bei 8 s), RAM auf dem ESP32 ist hier kein entscheidendes Kriterium.
- Vorläufige Wahl 8 s: Kompromiss zwischen Sprungverlust (8,5 %) und aufgefüllten Werten (15,1 %); entspricht dem nominellen REFIT-Takt (ca. 8 s) und liegt nahe am häufigsten Abstand (7 s).
- Einschränkung: Gezählt werden Sprünge zwischen Nachbarpunkten, nicht echte Geräteereignisse. Ein Schaltvorgang kann sich über mehrere Zeilen verteilen, und kurze Spitzen unter einem Rasterabstand gehen auf groben Rastern verloren.
- Erneut prüfen, sobald Labels vorliegen: welche Lasttypen verlieren auf welchem Raster Events.

## E8 Abtastung der Shelly – vorläufig
- In der offiziellen API-Doku keine einstellbare Meldeperiode gefunden.
- Der ESP32 fragt `Switch.GetStatus` (Feld `apower`) mit festem Timer im gewählten Raster ab.
- Offen: interne Aktualisierungsrate von `apower` → früh messen (einige Minuten lang jede Sekunde abfragen).
- Option für Aufgabe 2: `aenergy.by_minute` liefert die Energie je abgeschlossener Minute.

## E9 Code-Konventionen – fest
- Python mit venv, Abhängigkeiten in requirements.txt, Repository `thesis-refit`, Daten und venv per .gitignore ausgeschlossen.
- Zugangsdaten (z. B. WLAN-Passwort für den ESP32) liegen in Dateien, die per .gitignore ausgeschlossen sind (`.env`, `secrets.h`).
- Alle Namen im Code (Variablen, Funktionen, Spalten, Ausgabetexte) auf Englisch.

## E10 Sprache und Format der Arbeit – fest
- Die Arbeit wird auf Deutsch geschrieben, in LaTeX (Vorlage HTW-Thesis). Dieses Protokoll ebenfalls auf Deutsch, der Code bleibt englisch (E9).

## E11 Hardware – bestellt
- Mikrocontroller: ESP32-S3-DevKitC-1 N16R8 (Nachbau von diymore, 2 Stück): 16 MB Flash, 8 MB PSRAM.
- Messsteckdose: Shelly Plug M Gen3 (2 Stück), EU-Version für Schuko/Typ-F-Steckdosen, 220–240 V, max. 13 A / 3000 W (ohmsche Last), lokale HTTP-Schnittstelle.
- Folgerungen für den Messaufbau:
  - Die Summe der Testgeräte muss deutlich unter 3000 W bleiben → Wasserkocher mit höchstens ca. 2200 W wählen.
  - Der Monitor braucht ein Eingangssignal (z. B. Laptop), sonst geht er in Standby und liefert keine Dauerlast.
  - Die Testgeräte hängen über eine Mehrfachsteckdose an einer Messsteckdose.
- Offen: Begründung der Hardwahl gegenüber Alternativen im Kapitel Technologieauswahl.

## E12 Eventfenster: Punkte nach dem Sprung – vorläufig: höchstens 2
- Folgt aus N1 (Meldezeit ≤ 30 s): bei 8-s-Raster und 5-s-Webseitenaktualisierung ergibt n = 2 im ungünstigsten Fall 29 s, n = 3 schon 37 s.
- Punkte **vor** dem Sprung kosten keine Wartezeit und können frei ergänzt werden (z. B. als Grundlast-Referenz).
- Offen: Ob 2 Punkte nach dem Sprung zur Unterscheidung der Lasttypen ausreichen, wird experimentell geprüft: Klassifikator mit n = 1, 2, 3, 4 trainieren und Macro-F1 vergleichen. Bringt n = 3 oder 4 einen deutlichen Gewinn, wird N1 neu abgewogen.

## E13 Übertragung zur Webseite – offen
- Die Webseite lädt einmal und holt danach nur kleine JSON-Daten nach, statt die ganze Seite neu zu laden.
- Varianten: Abfrage im festen Intervall (≤ 5 s, Polling) oder Push vom ESP32 (Server-Sent Events / WebSocket), bei dem die Wartezeit der Webseite praktisch entfällt.
- Wird in der Technologieauswahl entschieden.

## E14 Motorlast im Praxistest: Gefriergerät statt Ventilator – offen (mit Betreuer abzustimmen)
- Vorschlag: Der Ventilator wird im Praxistest durch ein Gefriergerät ersetzt.
- Begründung:
  - Der Ventilator liegt in der Leistung zu nah am Monitor (beide voraussichtlich einige zehn Watt); die beiden Lasttypen wären im Praxistest kaum unterscheidbar. Ein Gefrierkompressor liegt voraussichtlich deutlich höher.
  - Gefriergeräte kommen in vielen REFIT-Häusern vor (Häuser 1, 3, 4, 6, 7, 8, 10, 17, 18, 20), Ventilatoren nur in einem (Haus 2). Der Praxistest prüft damit einen Lasttyp, den das Modell tatsächlich gelernt hat.
  - Das Gefriergerät schaltet selbstständig im Takt und liefert ein natürliches Normalprofil für die Anomalieerkennung (Aufgabe 2).
  - Die Einschränkung aus E2 (selbstständiges vs. manuelles Schalten) entfällt.
- Folge: Die Schaltzeitpunkte des Gefriergeräts werden über die zweite Messsteckdose direkt vor dem Gerät automatisch erfasst; Wasserkocher und Monitor werden manuell protokolliert.
- Noch zu prüfen: Leistungsangabe des Gefriergeräts, ob „No Frost" (Abtauheizung), Aufstellort (alle drei Geräte müssen an dieselbe Messsteckdose).
- Bei Zustimmung: „Ventilator" überall durch „Gefriergerät" ersetzen (Exposé-Bezug, E2, Anforderungen R4).

## E15 Zuordnung der REFIT-Geräte zu Lasttypen – fest
- Umgesetzt in src/build_channel_map.py, Ergebnis in data/processed/channel_map.csv (eine Zeile pro Kanal: Haus, Kanal, bereinigter Name, Lasttyp, Notiz, Ausschlussgrund).
- Namensbereinigung: alles ab „(" abschneiden, Leerzeichen am Rand entfernen, Kleinschreibung, Bindestrich → Leerzeichen. 34 verschiedene bereinigte Namen.
- Zuordnung nach Gerätename:
  - Kurze Hochlast: Wasserkocher, Toaster, Mikrowelle.
  - Motorlast: Kühlschrank, Gefriergerät, Kühl-Gefrier-Kombination, Gefriertruhe, Luftentfeuchter (Kompressor).
  - Dauerlast: Computer (alle Varianten), Fernseher (alle Varianten), Spielkonsole.
  - Ausgeschlossen: Waschmaschine, Waschtrockner, Wäschetrockner, Geschirrspüler (Mischbetrieb aus Heizen und Motor in mehreren Phasen); Heizlüfter (hohe Leistung, aber stundenlang); Router, Netzwerk, Vivarium, Teichpumpe (fast immer an, kaum Schaltereignisse); Hi-Fi (siehe unten); Küchenmaschinen, Brotbackautomat, Deckenventilator (zu selten oder unklar); „???" (unbekannte Geräte).
- Hi-Fi nachträglich ausgeschlossen (nach E16): Im Histogramm von Haus 2 hat die Hi-Fi-Anlage nur zwei Leistungsniveaus, 0 W und ca. 16 W. Bei einer Schwelle von 15 W entstanden durch 1-W-Schwankungen ca. 30.700 Schein-Events (≈ 45 pro Tag). Eine Schwelle zwischen 0 und 16 W wäre möglich, aber ein Wechsel um ca. 16 W ist im Gesamtsignal des Hauses nicht erkennbar; solche Labels könnte das Modell nicht lernen.
- **Einzelne Kanäle zusätzlich ausgeschlossen** (Liste `excluded_channels` im Skript, Grund in der Spalte `exclude_reason`), weil ihr Standby-Niveau auf der Dauerlast-Schwelle von 15 W liegt und dadurch Flackern (Schein-Events durch Schwankungen um die Schwelle) entsteht. Grundlage: Ereigniszahlen aller Häuser (E16) und Histogramme (reports/figures/histogram_house6.png, …house8.png, …house17.png):

| Haus | Kanal | Gerät | ON-Events bei 15 W | Standby-/Leerlaufniveau | Betriebsniveau |
|---|---|---|---|---|---|
| 6 | 5 | tv/satellite | 148.916 (≈ 230/Tag) | ca. 10–20 W | ca. 100–130 W |
| 8 | 6 | computer | 107.729 (≈ 165/Tag) | ca. 15–25 W | ca. 50 W und 95–110 W |
| 17 | 6 | television site | 109.970 (≈ 170/Tag) | ca. 15–25 W | ca. 50–100 W |

- Verworfene Alternative: eigene Schwelle je Kanal (z. B. 50 W für diese drei). Würde die Daten erhalten, erfordert aber eine Ausnahmeliste von Schwellen. Bei Bedarf als spätere Verbesserung, falls die Dauerlast zu wenige Beispiele hat.
- Mikrowelle als Hochlast: erweitert die Vielfalt der Hochlast-Beispiele (ca. 1–3 kW), damit das Modell auf den eigenen Wasserkocher (≤ 2200 W) übertragbar ist. Optional zu prüfen: Training mit und ohne Mikrowelle vergleichen.
- Unbekannte Namen werden als „unknown" markiert und ausgegeben (statt stillschweigend ausgeschlossen), damit keine Schreibvariante übersehen wird.
- Ergebnis (180 Gerätekanäle in 20 Häusern), Verlauf der Ausschlüsse:

| Lasttyp | Ursprünglich | Nach Hi-Fi-Ausschluss | Nach Einzelausschluss |
|---|---|---|---|
| Kurze Hochlast | 42 | 42 | 42 |
| Dauerlast | 39 | 34 | 31 |
| Motorlast | 36 | 36 | 36 |
| Ausgeschlossen | 63 | 68 | 71 |

- Befunde für später:
  - Häuser 1 und 16 haben keinen Hochlast-Kanal → relevant für die Aufteilung in Training und Test.
  - Haus 12: Toaster und Fernseher laut ReadMe „Nothing Recorded" → 0 Events; Wasserkocher nur 13 Events.
  - Haus 7, Kanal 3 (Gefriergerät 2): Gerätewechsel am 23.11.2013 laut ReadMe; noch nicht berücksichtigt.

## E16 Event-Definition im Gerätekanal: Zustandswechsel statt Einzelsprung – vorläufig
- Befund aus src/count_events_per_channel.py (Haus 2, 8-s-Raster, Sprungschwelle 30 W): ON- und OFF-Zahlen pro Kanal passen nicht zusammen, obwohl jedes Einschalten ein Ausschalten haben muss.

| Gerät | ON | OFF |
|---|---|---|
| Kühl-Gefrier-Kombination | 8.927 | 10.322 |
| Fernseher | 1.447 | 432 |
| Mikrowelle | 4.276 | 4.599 |
| Toaster | 795 | 1.040 |
| Hi-Fi | 59 | 57 |
| Wasserkocher | 8.335 | 12.303 |

- Ursache, sichtbar im Plot eines Wasserkocher-Vorgangs (Haus 2, 23.09.2013 06:32, reports/figures/event_house2_channel8.png): ein Vorgang mit ca. 2.650 W über ca. 3 min erzeugt mehrere Zählungen:
  - Schwankungen während des Betriebs (ca. ±30–50 W bei 2,6 kW) überschreiten die Schwelle und zählen als zusätzliche ON- und OFF-Events.
  - Das Ausschalten verläuft in zwei Schritten (ca. 2.630 W → 40 W → 0 W); beide Schritte zählen als OFF.
- Folgerung: Ein fester Einzelsprung-Schwellwert ist für die Labelerzeugung ungeeignet.
- **Definition:** Ein Gerät ist „an", wenn seine Leistung über einer Einschaltschwelle liegt. Ein Event ist ein Wechsel dieses Zustands (aus → an = ON, an → aus = OFF). Schwankungen während des Betriebs und mehrstufiges Ausschalten erzeugen dann genau ein Event. Umgesetzt als Funktion `detect_events` in src/detect_events_house.py.
- **„An" bedeutet „in Benutzung", Standby zählt als „aus".** Begründung:
  - Für die Person im Haushalt ist relevant, dass ein Gerät benutzt wird (F1), nicht dass es in Standby wechselt.
  - Standby-Wechsel (wenige Watt) gehen im Gesamtsignal des Hauses unter, das ständig um mehrere zehn Watt schwankt; solche Labels könnte das Modell nicht lernen.
  - Standby ist eine kleine, nahezu konstante Last und gehört zur Grundlast, nicht zu den Ereignissen.
  - Für Aufgabe 2 ist ebenfalls die aktive Nutzung entscheidend (z. B. ungewöhnlich lange Betriebsdauer).
  - Verworfene Alternative: drei Zustände (aus, Standby, an) – mehr Klassen für seltene, kaum sichtbare und für den Nutzer uninteressante Ereignisse.
- **Wahl der Einschaltschwelle anhand der Leistungsverteilung** (src/plot_power_histograms.py, reports/figures/histogram_house2.png, logarithmische Häufigkeitsachse; für Dauerlast Ausschnitt 0–150 W bzw. 0–300 W): Die Schwelle liegt in einem dünn besetzten Bereich zwischen dem Niveau „aus/Standby" und dem Betriebsniveau, nie auf einem Niveau, auf dem das Gerät verweilt.

| Gerät (Haus 2) | Aus | Betrieb | Befund |
|---|---|---|---|
| Wasserkocher | 0 W | 2.500–2.900 W | klare Lücke |
| Toaster | 0 W | ca. 900–1.000 W | kleine Gruppen bei 100–500 W |
| Mikrowelle | 0 W | ca. 1.000–1.200 W | kleine Gruppe bei 100–300 W |
| Kühl-Gefrier-Kombination | 0 W | ca. 80–110 W (Kompressor), Gruppe bei 170–190 W | klare Lücke unter 80 W |
| Fernseher | 0 W | ca. 20–65 W (je nach Bildhelligkeit) | kaum Werte zwischen 2 und 15 W, kein sichtbares Standby-Niveau |
| Hi-Fi | 0 W | ca. 12–25 W, Maximum bei 16 W | Schwelle 15 W liegt mitten im Niveau → ausgeschlossen (E15) |

- **Einschaltschwellen pro Lasttyp:** kurze Hochlast **500 W** (vorher 200 W, die in den kleinen Gruppen von Mikrowelle und Toaster lagen), Motorlast **30 W**, Dauerlast **15 W**.
- Zustandswechsel über lange Ausfälle zählen nicht (beide Nachbarpunkte müssen gültig sein).
- Ergebnis Haus 2:

| Gerät | Lasttyp | Schwelle | ON | OFF | ≈ ON pro Tag |
|---|---|---|---|---|---|
| Kühl-Gefrier-Kombination | Motorlast | 30 W | 7.829 | 7.848 | 11 |
| Fernseher | Dauerlast | 15 W | 1.443 | 1.441 | 2 |
| Mikrowelle | Hochlast | 500 W | 3.247 | 3.247 | 5 |
| Toaster | Hochlast | 500 W | 614 | 616 | 1 |
| Wasserkocher | Hochlast | 500 W | 3.529 | 3.527 | 5 |

- Robustheit: Die Erhöhung der Hochlast-Schwelle von 200 auf 500 W verändert die Zahlen nur um 0,3 % (Wasserkocher), 1,8 % (Mikrowelle) und 4,8 % (Toaster). Die Events hängen also kaum von der genauen Schwelle ab, solange sie in der Lücke liegt.
- **Ergebnis aller Häuser** (src/detect_events_house.py, 109 relevante Kanäle in 20 Häusern, gespeichert in data/processed/event_counts.csv):

| Lasttyp | Kanäle | ON-Events | Anteil | ≈ ON je Kanal |
|---|---|---|---|---|
| Motorlast | 36 | 372.180 | 72 % | 10.300 |
| Kurze Hochlast | 42 | 78.998 | 15 % | 1.900 |
| Dauerlast | 31 | 63.214 | 12 % | 2.000 |

- Vor dem Einzelausschluss (E15) hatte die Dauerlast 429.829 ON-Events; 85 % davon stammten aus drei flackernden Kanälen.
- Klassenbalance: Motorlast dominiert deutlich (ca. 5- bis 6-mal so viele Events wie die anderen Klassen), weil Kompressoren mehrmals pro Stunde schalten. Beim Training zu berücksichtigen (z. B. Gewichtung oder Unterabtastung der Motorlast).
- ON und OFF wechseln sich innerhalb eines zusammenhängenden Abschnitts ab. Über lange Ausfälle hinweg kann ein Wechsel verloren gehen, daher weichen ON und OFF um einige Events ab.
- Noch auffällig, aber nicht blockierend: Haus 10 Fernseher (119 ON / 59 OFF, einzige deutliche Abweichung); Haus 16 und 17 Computer (10.611 bzw. 6.409 ON, ca. 9–15 pro Tag, möglicherweise leichtes Flackern).
- Offen: Mindestdauer für An- und Aus-Phasen; Umgang mit Gerätewechseln laut ReadMe.

---

## Offene Fragen
- **Sprungschwelle:** 100 W ist zu hoch für den Praxistest. Monitor und Ventilator springen voraussichtlich nur um einige zehn Watt und würden nicht erkannt. Die Schwelle muss so niedrig liegen, dass diese Sprünge erfasst werden. Im REFIT-Gesamtsignal erzeugt eine niedrige Schwelle aber vermutlich viele Fehl-Events. Leistung der eigenen Testgeräte messen, sobald die Shelly da ist.
- **Monitor vs. Ventilator:** Beide haben vermutlich ähnlich kleine, konstante Leistung. Unterscheidung bei 8-s-Abtastung möglicherweise schwierig, unabhängig von der Fensterlänge (Anlaufspitzen von Motoren dauern meist deutlich unter 1 s). Wird durch E14 gelöst, falls umgesetzt.
- **Monitor im Gesamtsignal:** Ob ein Monitor (einige zehn Watt) im Signal der Messsteckdose klar genug erkennbar ist, mit der Shelly prüfen.
- Aufteilung Training/Validierung/Test: nach Häusern und/oder Zeitblöcken – welche Häuser.
- Quelle und Format der annotierten REFIT-Anomalien (Rashid et al. 2019).
- Profilfenster: 30 oder 60 min, Schrittweite.
- Zeitraum des Leistungsgraphen auf der Webseite (F6).