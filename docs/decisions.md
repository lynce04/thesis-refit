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
- Das Modell gibt nur Lasttyp und Richtung aus, nicht das konkrete Gerät. Im Praxistest ist jedem Lasttyp genau ein Gerät zugeordnet, sodass die Webseite über eine einfache Zuordnungstabelle den Gerätenamen anzeigen kann. Einschränkung: Zwei Geräte desselben Lasttyps an derselben Messsteckdose sind nicht unterscheidbar.
- Verworfene Alternative: Geräteklassen mit Nachtraining auf eigenen Daten (widerspricht „eigene Daten nicht zum Training").
- Hinweis: Die Testgeräte für den Praxistest werden voraussichtlich angepasst (E14: Gefriergerät statt Ventilator, E22: Fernseher statt Monitor; Messwerte in E23). Die Lasttypen bleiben gleich.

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
- Test auf Haus 1 mit 2-Minuten-Füllgrenze und Sprungschwelle 100 W (src/exploration/inspect_resampling.py, src/exploration/inspect_events_per_grid.py):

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
- Folge (bestätigt durch eigene Messungen, E23): Vorgänge, die kürzer als ein Rasterabstand sind (z. B. ein Fernseher, der nach 7 s wieder ausgeschaltet wird, oder die 2-s-Anlaufspitze eines Kompressors), können im 8-s-Raster ganz verschwinden oder nur zufällig erfasst werden.
- Erneut prüfen, sobald Labels vorliegen: welche Lasttypen verlieren auf welchem Raster Events.

## E8 Shelly: Einrichtung und Aktualisierungsrate – Befund: mindestens 1 Messwert pro Sekunde
- Gerät: Shelly Plug M Gen3, Modell `S3PL-30110EU`, Firmware `2.1.99-plugmg3prod1` (fw_id 20260724-091254/g5c1988a). Ein Update auf 2.2.0 wurde angestoßen, aber nicht installiert. Die Version bleibt während aller Messungen unverändert.
- **Konfiguration** (eingerichtet am 11.12.2026, über die lokale RPC-Schnittstelle geprüft):
  - Cloud aus, eigener WLAN-Zugangspunkt aus, Bluetooth-Steuerung aus, MQTT aus, ausgehender WebSocket aus, Matter aus → keine Messdaten verlassen das lokale Netz (N8a).
  - Relais an; Einschaltverhalten nach Stromausfall `restore_last` (vorher `off`; wichtig, damit z. B. das Gefriergerät nach einem Stromausfall wieder Strom bekommt).
  - Feste IP-Adresse 192.168.178.83 über den Router.
  - Kein Gerätepasswort (vorerst; vereinfacht die Abfrage-Skripte).
  - Zeitsynchronisation über `time.cloudflare.com`: Die Shelly holt nur die Uhrzeit aus dem Internet und sendet keine Messdaten → vereinbar mit N8a.
- Der ESP32 fragt `Switch.GetStatus` (Feld `apower`) mit festem Timer im gewählten Raster ab. In der API-Doku keine einstellbare Meldeperiode gefunden.
- **Messung der Aktualisierungsrate** (src/measurement/measure_shelly_rate.py, 1 Abfrage pro Sekunde):

| Lauf | Last | Dauer | Abfragen mit Antwort | Wertänderungen | Abstand zwischen Änderungen: min / Median / max | Ausfälle |
|---|---|---|---|---|---|---|
| 1 | Monitor | 300 s | 300 | 99 | 1 s / 1 s / 20 s | – (ohne Fehlerbehandlung) |
| 2 | Monitor | 300 s | 300 | 123 | 1 s / 2 s / 19 s | 0 |
| 3 | Fernseher, mit Schaltvorgängen | 300 s | 295 | 69 | 1 s / 1 s / 60 s | 2 Abfragen |
| 4 | Wasserkocher | 300 s | 300 | 107 | 1 s / 1 s / 5 s | 0 |
| 5 | Gefriergerät | 3.600 s | 3.421 | – | – | 1 Lücke von 175 s, 1 von 3 s |

  - Der Wert ändert sich teils im Sekundenabstand → die Shelly misst **mindestens einmal pro Sekunde**. Für das 8-s-Raster mehr als ausreichend.
  - Längere Abstände entstehen, weil die Last konstant ist (Anzeigeauflösung 0,1 W), nicht weil keine neue Messung vorliegt.
  - Ob die Shelly schneller als 1 Hz aktualisiert, ist mit 1 Abfrage pro Sekunde nicht prüfbar; für uns unerheblich.
- **Zuverlässigkeit:**
  - Einzelne Abfragen bleiben ohne Antwort (2 von 295 in Lauf 3). Ein früherer Lauf ohne Fehlerbehandlung brach dadurch mit `TimeoutError` ab.
  - In Lauf 5 war die Shelly ca. 3 Minuten nicht erreichbar (13:25:58 → 13:28:52). Die Shelly hat nicht neu gestartet (Laufzeit danach ca. 3 h ohne Unterbrechung) und hatte guten Empfang (−35 dBm) → Ursache vermutlich WLAN von Laptop oder Router.
  - Folge: Jeder Abfrage-Code (Skripte und später der ESP32) muss fehlende Antworten abfangen; im Praxistest werden Ausfälle protokolliert und in der Evaluation berücksichtigt.
  - Skript angepasst: Fehlerbehandlung (`try/except requests.RequestException`, Zähler `failed`) und sofortiges Speichern jedes Messwerts in die CSV-Datei (bei Abbruch gehen keine Daten verloren).
- Option für Aufgabe 2: `aenergy.by_minute` liefert die Energie je abgeschlossener Minute.

## E9 Code-Konventionen – fest
- Python mit venv, Abhängigkeiten in requirements.txt, Repository `thesis-refit`, Daten und venv per .gitignore ausgeschlossen.
- Zugangsdaten (z. B. WLAN-Passwort für den ESP32) liegen in Dateien, die per .gitignore ausgeschlossen sind (`.env`, `secrets.h`).
- Alle Namen im Code (Variablen, Funktionen, Spalten, Ausgabetexte) auf Englisch.
- Gemeinsam genutzte Einstellungen (Raster, Füllgrenze, Einschaltschwellen, Anker-Toleranz `ANCHOR_TOLERANCE`, Mindestsprung `MIN_JUMP_W`) und Funktionen (`to_grid`, `detect_events`, `find_anchor`) stehen nur in src/common/event_utils.py und werden von den Skripten importiert. So nutzen alle Skripte garantiert dieselben Werte.
- **Ordnerstruktur (seit 14.12.2026):** `src/common/` (event_utils.py), `src/preprocessing/` (Pipeline: build_channel_map, build_event_dataset, split_dataset), `src/training/` (baseline, smoke_test_tflite, später Modelle), `src/measurement/` (Shelly), `src/exploration/` (einmalige Analysen hinter E4–E20). `src` ist ein Python-Paket (`__init__.py`); Skripte werden aus dem Repo-Hauptordner mit `python -m src.<ordner>.<skript>` gestartet, Importe lauten `from src.common.event_utils import …`. Verschoben mit `git mv` in einem eigenen Commit (Verlauf je Datei bleibt erhalten, `git log --follow`). Pipeline-Befehle im README.
- Ältere Skripte in `src/exploration/` (detect_events.py, detect_events_house.py, count_events_per_channel.py, plot_power_histograms.py, plot_event.py) enthalten noch eigene Kopien von Raster, Füllgrenze, Schwellen bzw. `detect_events` (detect_events.py noch mit 200-W-Schwelle). Sie werden **bewusst nicht geändert**: Sie dokumentieren, wie die Zahlen in E4–E16 entstanden sind, und gehören nicht zur Pipeline. Die Pipeline (`src/preprocessing/`) nutzt ausschließlich `src/common/event_utils.py` (N10).
- Textdateien (requirements.txt, Ausgaben in reports/) als UTF-8 speichern. In Windows PowerShell erzeugt `>` UTF-16; stattdessen `| Out-File -Encoding utf8` verwenden.
- Eigene Messdaten (Shelly) liegen in data/raw/ (z. B. tv.csv, kettle.csv, freezer.csv) und werden nicht committet (N8a).

## E10 Sprache und Format der Arbeit – fest
- Die Arbeit wird auf Deutsch geschrieben, in LaTeX (Vorlage HTW-Thesis). Dieses Protokoll ebenfalls auf Deutsch, der Code bleibt englisch (E9).

## E11 Hardware – geliefert
- Mikrocontroller: ESP32-S3-DevKitC-1 N16R8 (Nachbau von diymore, 2 Stück): 16 MB Flash, 8 MB PSRAM.
- Messsteckdose: Shelly Plug M Gen3 (2 Stück), EU-Version für Schuko/Typ-F-Steckdosen, 220–240 V, max. 13 A / 3000 W (ohmsche Last), lokale HTTP-Schnittstelle. Einrichtung und Firmware: E8.
- Folgerungen für den Messaufbau:
  - Die Summe der Testgeräte muss deutlich unter 3000 W bleiben → Wasserkocher mit höchstens ca. 2200 W wählen. Gemessen: 2.085 W (E23) ✓.
  - Die Testgeräte hängen über eine Mehrfachsteckdose an einer Messsteckdose.
  - Fremde Geräte (z. B. Fire-TV-Stick des Fernsehers) an eine separate Steckdose, nicht hinter die Messsteckdose.
- Offen: Begründung der Hardwahl gegenüber Alternativen im Kapitel Technologieauswahl.

## E12 Eventfenster: Punkte nach dem Sprung – fest: 2 (Experiment 17.12.2026)
- Folgt aus N1 (Meldezeit ≤ 30 s): bei 8-s-Raster und 5-s-Webseitenaktualisierung ergibt n = 2 im ungünstigsten Fall 29 s, n = 3 schon 37 s.
- Punkte **vor** dem Sprung kosten keine Wartezeit und können frei ergänzt werden (z. B. als Grundlast-Referenz).
- Seit E18 zählen die Punkte ab dem Sprung im Gesamtsignal (Anker), nicht ab dem Event im Gerätekanal. Das entspricht dem Betrieb auf dem ESP32.
- **Experiment** (src/training/experiment_points_after.py, Ergebnis reports/e12_points_after.csv): eigener Datensatz mit 4 Punkten nach dem Sprung (`build_event_dataset 4`, `split_dataset 4`; **dieselben 803.052 Fenster**, nur 2 Werte länger), daraus n = 1–4 abgeschnitten. TCN wie in E28 (Seed 0, volle Klassengewichte), Bewertung nur auf der Validierung.

| n | Fensterlänge | Epochen | Macro-F1 (val) | F1 cont_off / cont_on | F1 motor_off / motor_on |
|---|---|---|---|---|---|
| 1 | 8 | 54 | 0,669 | 0,255 / 0,340 | 0,808 / 0,869 |
| 2 | 9 | 113 | 0,677 | 0,255 / 0,357 | 0,803 / 0,890 |
| 3 | 10 | 67 | 0,679 | 0,248 / 0,356 | 0,820 / 0,893 |
| 4 | 11 | 126 | 0,681 | 0,265 / 0,356 | 0,818 / 0,891 |

- **Entscheidung nach der vorher festgelegten Regel (≥ 3 Prozentpunkte, E24):** n = 3 bringt +0,2, n = 4 +0,4 Prozentpunkte → **n = 2 bleibt**, N1 (30 s) muss nicht neu abgewogen werden.
- Kontrolle: n = 2 ergibt exakt denselben Wert wie TCN 2 in E28 (0,677, 113 Epochen) → gleiche Fenster, Seed wirkt, Ergebnis reproduzierbar.
- Befund: Auch 16 s mehr Signal nach dem Sprung verbessern die Trennung Dauerlast ↔ Motorlast nicht (F1 Dauerlast praktisch unverändert). Der erwartete Effekt (Abfall der Kompressorleistung, E23) dauert Minuten und ist in 32 s nach dem Sprung kaum sichtbar.

## E13 Übertragung zur Webseite – offen
- Die Webseite lädt einmal und holt danach nur kleine JSON-Daten nach, statt die ganze Seite neu zu laden.
- Varianten: Abfrage im festen Intervall (≤ 5 s, Polling) oder Push vom ESP32 (Server-Sent Events / WebSocket), bei dem die Wartezeit der Webseite praktisch entfällt.
- Wird in der Technologieauswahl entschieden.

## E14 Motorlast im Praxistest: Gefriergerät statt Ventilator – fest (eigene Wahl, im Treffen mit Prof. Rodner kurz erwähnen)
- Vorschlag: Der Ventilator wird im Praxistest durch ein Gefriergerät ersetzt.
- Begründung:
  - Ein Ventilator zieht voraussichtlich nur einige zehn Watt; kleine Sprünge sind durch den Mindestsprung von 15 W (E20) gefährdet (vgl. Monitor in E22). Das Gefriergerät springt gemessen um ca. +70 W / −51 W (E23).
  - Gefriergeräte kommen in vielen REFIT-Häusern vor (Häuser 1, 3, 4, 6, 7, 8, 10, 17, 18, 20), Ventilatoren nur in einem (Haus 2). Der Praxistest prüft damit einen Lasttyp, den das Modell tatsächlich gelernt hat. Die gemessenen Sprünge liegen in der Größenordnung von REFIT-Motorlast (Median EIN 102 W, AUS 77 W, E20).
  - Das Gefriergerät schaltet selbstständig im Takt und liefert ein natürliches Normalprofil für die Anomalieerkennung (Aufgabe 2).
  - Die Einschränkung aus E2 (selbstständiges vs. manuelles Schalten) entfällt.
- Gerät: Bomann-Gefriertruhe (Deckel oben). Am Gerät nur ein Chargenaufkleber (Batch BAEKA, 32KHS305060), kein lesbares Typenschild mit Leistungsangabe → Leistung durch Messung bestimmt (E23). Keine Abtauheizung (No Frost) beobachtet.
- Folge: Die Schaltzeitpunkte des Gefriergeräts werden über die zweite Messsteckdose direkt vor dem Gerät automatisch erfasst; Wasserkocher und Dauerlast-Gerät werden manuell protokolliert.
- Noch zu prüfen: Aufstellort (alle drei Geräte müssen an dieselbe Messsteckdose bzw. Mehrfachsteckdose); Ventilator zum Vergleich messen, falls vorhanden.
- Bei Zustimmung: „Ventilator" überall durch „Gefriergerät" ersetzen (Exposé-Bezug, E2, Anforderungen R4).

## E15 Zuordnung der REFIT-Geräte zu Lasttypen – fest
- Umgesetzt in src/preprocessing/build_channel_map.py, Ergebnis in data/processed/channel_map.csv (eine Zeile pro Kanal: Haus, Kanal, bereinigter Name, Lasttyp, Notiz, Ausschlussgrund in der Spalte `exclude_reason`, leer wenn nicht ausgeschlossen).
- Namensbereinigung: alles ab „(" abschneiden, Leerzeichen am Rand entfernen, Kleinschreibung, Bindestrich → Leerzeichen. 34 verschiedene bereinigte Namen.
- Zuordnung nach Gerätename:
  - Kurze Hochlast: Wasserkocher, Toaster, Mikrowelle.
  - Motorlast: Kühlschrank, Gefriergerät, Kühl-Gefrier-Kombination, Gefriertruhe, Luftentfeuchter (Kompressor).
  - Dauerlast: Computer (alle Varianten), Fernseher (alle Varianten), Spielkonsole.
  - Ausgeschlossen: Waschmaschine, Waschtrockner, Wäschetrockner, Geschirrspüler (Mischbetrieb aus Heizen und Motor in mehreren Phasen); Heizlüfter (hohe Leistung, aber stundenlang); Router, Netzwerk, Vivarium, Teichpumpe (fast immer an, kaum Schaltereignisse); Hi-Fi (siehe unten); Küchenmaschinen, Brotbackautomat, Deckenventilator (zu selten oder unklar); „???" (unbekannte Geräte).
- Hi-Fi nachträglich ausgeschlossen (nach E16): Im Histogramm von Haus 2 hat die Hi-Fi-Anlage nur zwei Leistungsniveaus, 0 W und ca. 16 W. Bei einer Schwelle von 15 W entstanden durch 1-W-Schwankungen ca. 30.700 Schein-Events (≈ 45 pro Tag). Eine Schwelle zwischen 0 und 16 W wäre möglich, aber ein Wechsel um ca. 16 W ist im Gesamtsignal des Hauses nicht erkennbar; solche Labels könnte das Modell nicht lernen.
- **Einzelne Kanäle zusätzlich ausgeschlossen** (Liste `excluded_channels` im Skript, Grund in der Spalte `exclude_reason`). Grundlage: Ereigniszahlen aller Häuser (E16) und Histogramme (reports/figures/histogram_house6.png, …house8.png, …house10.png, …house16.png, …house17.png). Flackern bezeichnet Schein-Events durch Schwankungen der Leistung um die Schwelle.

| Haus | Kanal | Gerät | ON-Events bei 15 W | Befund im Histogramm | Grund |
|---|---|---|---|---|---|
| 6 | 5 | tv/satellite | 148.916 (≈ 230/Tag) | Standby ca. 10–20 W, Betrieb ca. 100–130 W | Standby-Niveau auf der Schwelle |
| 8 | 6 | computer | 107.729 (≈ 165/Tag) | Leerlauf ca. 15–25 W, Betrieb ca. 50 W und 95–110 W | Standby-Niveau auf der Schwelle |
| 17 | 6 | television site | 109.970 (≈ 170/Tag) | Standby ca. 15–25 W, Betrieb ca. 50–100 W | Standby-Niveau auf der Schwelle |
| 16 | 7 | computer site | 10.611 (≈ 15/Tag) | dicht verteilt von 0 bis ca. 170 W, keine Lücke | keine Trennung zwischen Standby und Nutzung möglich |
| 17 | 5 | computer site | 6.409 (≈ 9/Tag) | dicht verteilt von ca. 5 bis 190 W, keine Lücke | keine Trennung zwischen Standby und Nutzung möglich |
| 10 | 7 | television site | 119 (ON) / 59 (OFF) | fast nie unter 15 W, dicht verteilt von ca. 20 bis 200 W, kaum Werte bei 0 W | fast immer „an"; Events nur an Datenlücken bzw. Nullwerten |

- Verworfene Alternative: eigene Schwelle je Kanal (z. B. 50 W für die ersten drei). Würde Daten erhalten, erfordert aber eine Ausnahmeliste von Schwellen und hilft bei den Kanälen ohne Lücke nicht. Bei Bedarf als spätere Verbesserung.
- Mikrowelle als Hochlast: erweitert die Vielfalt der Hochlast-Beispiele (ca. 1–3 kW), damit das Modell auf den eigenen Wasserkocher (≤ 2200 W) übertragbar ist. Optional zu prüfen: Training mit und ohne Mikrowelle vergleichen.
- Unbekannte Namen werden als „unknown" markiert und ausgegeben (statt stillschweigend ausgeschlossen), damit keine Schreibvariante übersehen wird.
- Ergebnis (180 Gerätekanäle in 20 Häusern), Verlauf der Ausschlüsse:

| Lasttyp | Ursprünglich | Nach Hi-Fi-Ausschluss | Nach Einzelausschluss |
|---|---|---|---|
| Kurze Hochlast | 42 | 42 | 42 |
| Dauerlast | 39 | 34 | 28 |
| Motorlast | 36 | 36 | 36 |
| Ausgeschlossen | 63 | 68 | 74 |

- Befunde für später:
  - Häuser 1 und 16 haben keinen Hochlast-Kanal → relevant für die Aufteilung in Training und Test.
  - Haus 12: Toaster und Fernseher laut ReadMe „Nothing Recorded" → 0 Events; Wasserkocher nur 13 Events. Haus 13, Kanal 7 (Mikrowelle) nur 8 Events.
  - Gerätewechsel laut ReadMe noch nicht berücksichtigt, z. B. Haus 7 Kanal 3 (23.11.2013), Haus 10 Kanal 2 (17.10.2014; im Histogramm ein unerwartetes Niveau bei ca. 60 W, das die 500-W-Schwelle aber nicht berührt).
  - Haus 16, Fernseher: Standby bei ca. 5–15 W, die 15-W-Schwelle liegt am oberen Rand dieser Gruppe; eine Schwelle um 40 W wäre sauberer. Ereigniszahl (2.573, ≈ 4/Tag) plausibel, daher vorerst belassen.

## E16 Event-Definition im Gerätekanal: Zustandswechsel statt Einzelsprung – vorläufig
- Befund aus src/exploration/count_events_per_channel.py (Haus 2, 8-s-Raster, Sprungschwelle 30 W): ON- und OFF-Zahlen pro Kanal passen nicht zusammen, obwohl jedes Einschalten ein Ausschalten haben muss.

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
- **Definition:** Ein Gerät ist „an", wenn seine Leistung über einer Einschaltschwelle liegt. Ein Event ist ein Wechsel dieses Zustands (aus → an = ON, an → aus = OFF). Schwankungen während des Betriebs und mehrstufiges Ausschalten erzeugen dann genau ein Event. Umgesetzt als Funktion `detect_events` in src/common/event_utils.py.
- **„An" bedeutet „in Benutzung", Standby zählt als „aus".** Begründung:
  - Für die Person im Haushalt ist relevant, dass ein Gerät benutzt wird (F1), nicht dass es in Standby wechselt.
  - Standby-Wechsel (wenige Watt) gehen im Gesamtsignal des Hauses unter, das ständig um mehrere zehn Watt schwankt; solche Labels könnte das Modell nicht lernen.
  - Standby ist eine kleine, nahezu konstante Last und gehört zur Grundlast, nicht zu den Ereignissen.
  - Für Aufgabe 2 ist ebenfalls die aktive Nutzung entscheidend (z. B. ungewöhnlich lange Betriebsdauer).
  - Verworfene Alternative: drei Zustände (aus, Standby, an) – mehr Klassen für seltene, kaum sichtbare und für den Nutzer uninteressante Ereignisse.
- **Wahl der Einschaltschwelle anhand der Leistungsverteilung** (src/exploration/plot_power_histograms.py, reports/figures/histogram_house2.png, logarithmische Häufigkeitsachse; für Dauerlast Ausschnitt 0–150 W bzw. 0–300 W): Die Schwelle liegt in einem dünn besetzten Bereich zwischen dem Niveau „aus/Standby" und dem Betriebsniveau, nie auf einem Niveau, auf dem das Gerät verweilt.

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
- **Ergebnis aller Häuser** (src/exploration/detect_events_house.py, 106 relevante Kanäle in 20 Häusern, gespeichert in data/processed/event_counts.csv):

| Lasttyp | Kanäle | ON-Events | Anteil | ≈ ON je Kanal |
|---|---|---|---|---|
| Motorlast | 36 | 372.180 | 75 % | 10.300 |
| Kurze Hochlast | 42 | 78.998 | 16 % | 1.900 |
| Dauerlast | 28 | 46.075 | 9 % | 1.650 |

- Entwicklung der Dauerlast-Events: 429.829 (vor Einzelausschluss) → 63.214 (nach Ausschluss der drei Standby-Kanäle) → 46.075 (nach Ausschluss der Kanäle ohne Lücke bzw. ohne Aus-Zustand). Die beiden letzten Schritte entfernten zusammen ca. 89 % der ursprünglichen Dauerlast-Events, die fast alle Schein-Events waren.
- Klassenbalance: Motorlast dominiert deutlich (ca. 5- bis 8-mal so viele Events wie die anderen Klassen), weil Kompressoren mehrmals pro Stunde schalten. Beim Training zu berücksichtigen (z. B. Gewichtung oder Unterabtastung der Motorlast).
- ON und OFF wechseln sich innerhalb eines zusammenhängenden Abschnitts ab. Über lange Ausfälle hinweg kann ein Wechsel verloren gehen, daher weichen ON und OFF um einige Events ab. Nach den Ausschlüssen gibt es keine auffällige Abweichung mehr.
- Hinweis: event_counts.csv zählt die Schaltvorgänge in den Gerätekanälen, nicht die Trainingsbeispiele. Wie viele Events zu Fenstern werden, steht im Datenfluss in E20.
- **Zeitliche Genauigkeit (Befund aus E18):** Der Eventzeitpunkt ist als Überschreiten der Einschaltschwelle definiert. Bei mehrstufigem Ausschalten kann er 1–2 Rasterpunkte nach dem größten Leistungsabfall liegen (sichtbar am nach links verschobenen Versatz bei Motorlast AUS). Für die Labelerzeugung reicht diese Genauigkeit, weil die genaue Fensterposition seit E18 aus dem Gesamtsignal bestimmt wird.
- **Flackern innerhalb eines Kanals (Befund aus E19):** Bei Dauerlast stammen 77–87 % der doppelt vergebenen Anker aus demselben Kanal. Das Gerät pendelt kurz um die Schwelle und erzeugt dadurch zusätzliche AUS/EIN-Paare. Eine Mindestdauer für An- und Aus-Phasen würde das beheben (siehe Offen).
- Offen: Mindestdauer für An- und Aus-Phasen (Flackern, siehe oben); Umgang mit Gerätewechseln laut ReadMe.

## E17 Aufbau des Event-Datensatzes – erste Version, Fensterposition durch E18 ersetzt
- Hinweis: Die Zahlen und Klassenprofile in diesem Abschnitt beziehen sich auf die erste Version (Fenster am Event im Gerätekanal). Sie bleiben als Vergleich für E18 erhalten.
- Umgesetzt in src/preprocessing/build_event_dataset.py. Ergebnis: data/processed/events_dataset.npz (X, y) und data/processed/events_metadata.csv, jeweils in derselben Zeilenreihenfolge.
- Prinzip: Das **Label** stammt aus dem Gerätekanal (Wahrheit), das **Fenster** aus dem Gesamtsignal `Aggregate` (das, was das Modell später auch auf dem ESP32 sieht). Gerätekanäle dienen nur der Labelerzeugung.
- Fenster: 6 Rasterpunkte vor dem Bezugspunkt, der Bezugspunkt, 2 Punkte danach → 9 Werte (72 s) im 8-s-Raster, gleiche Lückenfüllung wie in E6. Begründung: Die Punkte davor zeigen das Grundniveau, sodass das Modell die Sprunghöhe relativ dazu bestimmen kann (gleicher Absolutwert kann je nach Grundlast einen großen oder kleinen Sprung bedeuten); mehrere Punkte mitteln Rauschen. 2 Punkte danach folgen aus N1 (E12).
- Labels: Lasttyp und Richtung kombiniert, 6 Klassen (`high_load_on`, `high_load_off`, `continuous_load_on`, `continuous_load_off`, `motor_load_on`, `motor_load_off`), entsprechend F1.
- Fenster werden verworfen, wenn sie nicht 9 Punkte haben (Anfang/Ende der Daten) oder eine Lücke (NaN) enthalten.
- Gespeichert werden Rohwerte in Watt. Normalisierung (z. B. Abzug des Mittelwerts der Punkte vor dem Sprung, Skalierung) wird beim Training entschieden.
- Ergebnis erste Version: 993.862 Fenster mit je 9 Werten. Verworfen: 554 von 994.416 Events (0,06 %).

| Klasse | Fenster | Events (E16) | Verworfen |
|---|---|---|---|
| motor_load_on | 371.928 | 372.180 | 252 |
| motor_load_off | 371.879 | 372.062 | 183 |
| high_load_on | 78.970 | 78.998 | 28 |
| high_load_off | 78.983 | 79.019 | 36 |
| continuous_load_on | 46.044 | 46.075 | 31 |
| continuous_load_off | 46.058 | 46.082 | 24 |

- Klassenanteile: Motorlast 74,8 %, Hochlast 15,9 %, Dauerlast 9,3 %.
- **Prüfung der Klassenprofile** (src/exploration/plot_class_profiles.py, reports/figures/class_profiles_unanchored.png, erzeugt mit Datensatz-Version 1, im Git-Verlauf reproduzierbar): pro Klasse Median und 25.–75. Perzentil der Fenster, jeweils nach Abzug des Mittelwerts der 6 Punkte vor dem Event.

| Klasse | Median der Änderung bei 0 s / +8 s / +16 s | Befund |
|---|---|---|
| high_load_on | ca. +320 / +970 / +1.500 W | Richtung stimmt; Sprung im Gesamtsignal meist **1–2 Punkte nach** dem Event im Gerätekanal; bei 0 s im Median erst ein Teil des Sprungs |
| high_load_off | ca. −420 / −940 / −1.330 W | wie oben, gespiegelt |
| motor_load_on | ca. +57 / +68 / +72 W | Sprung überwiegend am Eventpunkt |
| motor_load_off | ca. −37 / −45 / −49 W | Sprung überwiegend am Eventpunkt |
| continuous_load_on | ca. +2 / +4 / +13 W | im Gesamtsignal kaum sichtbar, verspätet |
| continuous_load_off | ca. −5 / −8 / −15 W | kaum sichtbar; Abfall beginnt teils schon vor dem Event |

- Folgerungen:
  - Die Labels haben die richtige Richtung (EIN nach oben, AUS nach unten) – die Pipeline ist grundsätzlich korrekt.
  - **Zeitversatz:** Der Sprung im Gesamtsignal liegt häufig um 8–16 s später als im Gerätekanal, besonders bei Hochlast (vermutlich nicht synchronisierte Sensoren, E3). Bei nur 2 Punkten nach dem Eventpunkt enthält ein Teil der Fenster den Sprung nur teilweise oder gar nicht. → E18.
  - **Dauerlast ist schwach:** Die typische Änderung im Gesamtsignal beträgt nur wenige bis ca. 15 W. Diese Klasse wird voraussichtlich am schwersten zu erkennen sein.
- Überlappende Events (zwei Geräte schalten kurz nacheinander): → E19.

## E18 Ausrichtung der Fenster am Sprung im Gesamtsignal – Prinzip fest, Toleranz vorläufig: ±2 Rasterpunkte
- Problem (aus E17): Der Eventzeitpunkt aus dem Gerätekanal und der Sprung im Gesamtsignal fallen oft nicht zusammen.
- Argument aus dem Systementwurf: Auf dem ESP32 gibt es keinen Gerätekanal. Das System muss einen Schaltvorgang am **Sprung im Gesamtsignal** erkennen (Exposé Kap. 3: „erkennt mögliche Schaltvorgänge") und das Fenster dort ausrichten. Die Trainingsfenster sollten deshalb genauso ausgerichtet sein wie im Betrieb.
- **Prinzip:** Der Zeitpunkt aus dem Gerätekanal dient nur noch als **Label-Quelle** und grenzt den Suchbereich ein. Ankerpunkt ist der größte Sprung im Gesamtsignal (ΔP[i] = P[i] − P[i−1]) in passender Richtung (EIN: größter Anstieg, AUS: größter Abfall) innerhalb der Toleranz um den Eventzeitpunkt. Das Fenster (6 Punkte davor, Anker, 2 danach) wird am Anker ausgerichtet. Damit beziehen sich die 2 Punkte nach dem Sprung (E12, N1) auf den tatsächlichen Sprung im Gesamtsignal.
- Umsetzung: Funktion `find_anchor` und Konstante `ANCHOR_TOLERANCE = 2` in src/common/event_utils.py (E9), verwendet in src/preprocessing/build_event_dataset.py. In den Metadaten stehen zusätzlich `event_time` (Gerätekanal), `anchor_time` (Fensterposition), `offset` (Anker minus Event in Rasterpunkten), `jump_w` (Sprunghöhe am Anker) und `label`.
- **Messung des Versatzes** (src/exploration/inspect_event_offset.py, Ausgabe reports/event_offset.txt): Für jedes Event Position des größten Sprungs in passender Richtung innerhalb von ±3 Rasterpunkten. Gibt es keinen Wert in passender Richtung, zählt das Event als „kein Sprung". Ohne diese Prüfung würden Gleichstände (viele ΔP = 0, weil REFIT nur bei Änderung erfasst und Lücken aufgefüllt werden) von `argmax` als Versatz −3 gezählt.

Anteil der Events je Versatz (in Rasterpunkten à 8 s):

| Klasse | −3 | −2 | −1 | 0 | +1 | +2 | +3 | kein Sprung | in ±2 |
|---|---|---|---|---|---|---|---|---|---|
| motor_load_on | 2,0 % | 5,3 % | 10,1 % | 55,0 % | 12,8 % | 8,9 % | 1,9 % | 3,9 % | 92,1 % |
| motor_load_off | 8,3 % | 15,0 % | 11,3 % | 40,7 % | 9,5 % | 8,2 % | 2,8 % | 4,4 % | 84,7 % |
| high_load_on | 2,8 % | 4,3 % | 8,4 % | 37,9 % | 16,8 % | 23,1 % | 4,2 % | 2,5 % | 90,5 % |
| high_load_off | 2,9 % | 4,7 % | 9,4 % | 38,7 % | 15,8 % | 22,1 % | 4,0 % | 2,4 % | 90,7 % |
| continuous_load_on | 7,6 % | 10,7 % | 10,7 % | 27,0 % | 15,3 % | 18,8 % | 7,1 % | 2,8 % | 82,5 % |
| continuous_load_off | 10,4 % | 14,9 % | 13,5 % | 25,7 % | 11,4 % | 14,9 % | 6,5 % | 2,7 % | 80,4 % |

Median des gefundenen Sprungs:

| Klasse | bei −3 | bei −2 | bei 0 | bei +3 |
|---|---|---|---|---|
| motor_load_on | +112 W | +120 W | +99 W | +121 W |
| motor_load_off | −56 W | −59 W | −70 W | −40 W |
| high_load_on | +1.234 W | +1.269 W | +1.968 W | +1.603 W |
| high_load_off | −1.277 W | −1.293 W | −1.900 W | −1.516 W |
| continuous_load_on | +9 W | +11 W | +51 W | +30 W |
| continuous_load_off | −16 W | −31 W | −36 W | −17 W |

- Befunde der Messung:
  - Häufigster Versatz ist bei allen Klassen 0, die Streuung ist aber breit. Bei Hochlast liegen 39 % bei +1/+2 – das erklärt den nur teilweisen Sprung bei 0 s im Klassenprofil (E17).
  - Motorlast AUS ist nach links verschoben (−2: 15 %, Median −59 W, also echte Sprünge): Das Gesamtsignal fällt, bevor der Gerätekanal die 30-W-Schwelle unterschreitet. Vermutete Ursache: Die Kompressorleistung fällt in mehreren Schritten, die Schwelle wird erst beim letzten kleinen Schritt unterschritten (siehe E16). Dauerlast AUS zeigt dasselbe Muster.
  - Negative Versätze bei EIN-Events (−1: 8–10 %) zeigen, dass auch der Gerätezähler gelegentlich später meldet als der Hauszähler.
  - Am Rand (±3) sind die gefundenen Sprünge bei Hochlast deutlich kleiner, bei Motorlast EIN größer als bei 0, bei Dauerlast EIN liegen sie bei −3/−2 auf Rauschniveau (9–11 W). Je weiter vom Event entfernt, desto häufiger gehört der gefundene Sprung zu einem anderen Gerät oder zum Rauschen.
  - 2,4–4,4 % der Events haben keinen Sprung in passender Richtung, auch 2,4 % der Hochlast-Events (> 500 W müssten sichtbar sein). Vermutung: Ausfälle des Gesamtsignals von 24–120 s, die flach aufgefüllt wurden (E6). Nicht weiter untersucht.
- **Entscheidung: Toleranz ±2 Rasterpunkte (±16 s).** Erfasst den Großteil der Events jeder Klasse einschließlich der echten −2-Sprünge bei Motorlast AUS. ±3 brächte nur 7–17 Prozentpunkte mehr, überwiegend mit kleineren oder rauschgroßen Sprüngen. Falsche Labels wiegen schwerer als verlorene Beispiele; die Verluste betreffen vor allem die ohnehin überrepräsentierte Motorlast.
- Verworfene Alternative: −1 … +2 (asymmetrisch, Annahme „Gesamtsignal hinkt hinterher"). Passt zu Hochlast, verliert aber 30 % von Motorlast AUS, deren Versatz in die Gegenrichtung zeigt.
- Events ohne Sprung in passender Richtung innerhalb der Toleranz werden verworfen; der ESP32 würde dort ebenfalls keinen Schaltvorgang erkennen.
- **Zwischenergebnis des Neuaufbaus** (ohne Mindestsprung, vor Bereinigung der gemeinsamen Anker): 946.482 Fenster.

| Klasse | Erste Version (E17) | Mit Ankerung | Behalten | davon verworfen: kein Anker | ungültiges Fenster |
|---|---|---|---|---|---|
| motor_load_on | 371.928 | 354.960 | 95,4 % | 17.121 | 99 |
| motor_load_off | 371.879 | 350.707 | 94,3 % | 21.258 | 97 |
| high_load_on | 78.970 | 76.299 | 96,6 % | 2.686 | 13 |
| high_load_off | 78.983 | 76.512 | 96,8 % | 2.494 | 13 |
| continuous_load_on | 46.044 | 43.955 | 95,4 % | 2.109 | 11 |
| continuous_load_off | 46.058 | 44.049 | 95,6 % | 2.020 | 13 |

- Es blieben mehr Fenster als nach der Messung mit ±3 erwartet (80–92 %). Grund: Ohne Mindestsprung akzeptiert `find_anchor` jeden Anstieg bzw. Abfall, auch sehr kleine. Ein Teil der Anker lag dadurch auf Rauschen → gelöst in E20.
- **Klassenprofile mit Ankerung** (Stand ohne Mindestsprung, nach Bereinigung E19; Vergleich mit E17; endgültige Profile mit 15 W in E20):

| Klasse | Median bei 0 s vorher (E17) | Median bei 0 s / +8 s / +16 s mit Ankerung |
|---|---|---|
| high_load_on | +320 W | +1.751 / +1.695 / +1.590 W |
| high_load_off | −420 W | −1.472 / −1.459 / −1.452 W |
| motor_load_on | +57 W | +96 / +85 / +80 W |
| motor_load_off | −37 W | −62 / −59 / −58 W |
| continuous_load_on | +2 W | +29 / +21 / +20 W |
| continuous_load_off | −5 W | −24 / −22 / −20 W |

- Befunde der Klassenprofile:
  - In allen sechs Klassen liegt der Sprung jetzt genau bei 0 s, die 6 Punkte davor sind flach (Median ≈ 0, schmales Band). **Die Ankerung erfüllt ihren Zweck.**
  - Die Bereinigung der gemeinsamen Anker (E19) verändert die Profile kaum (z. B. Hochlast EIN 1.756 → 1.751 W). Sie entfernt also nur Kopien und unklare Fälle, ohne die Daten zu verzerren.
  - Nach dem Sprung fällt der Median leicht ab. Zwei Ursachen: (1) Physik – Kompressoren ziehen beim Anlauf mehr Leistung (bestätigt am eigenen Gefriergerät: ca. 69 W nach dem Start, ca. 51 W vor dem Abschalten, E23), manche Hochlastgeräte takten oder schalten schnell wieder ab; (2) Auswahleffekt – weil der größte Sprung gewählt wird, wird bevorzugt ein Zeitpunkt gewählt, an dem zufälliges Rauschen den Sprung vergrößert; der nächste Punkt fällt zurück (Regression zur Mitte). Der Effekt war dort am stärksten, wo der echte Sprung klein ist (Dauerlast: −27 %). Bestätigt in E20: Nach Entfernen der Rauschanker sinkt der Abfall bei Dauerlast auf ca. −10 %.
  - Hoch- und Motorlast EIN sind sauber (25. Perzentil bei 0 s ca. +950 W bzw. +50 W). Bei Dauerlast lag das 25. Perzentil bei 0 s nur bei ca. ±3 W → Rauschanker → E20.
- Endgültiger Datensatz und Datenfluss: siehe E20.

## E19 Gemeinsame Anker (überlappende Events) – vorläufig
- Befund (src/exploration/inspect_shared_anchors.py, Datensatz ohne Mindestsprung, vor Bereinigung): 18.271 Anker werden von mehr als einem Event beansprucht (37.504 Fenster, 4 %). Zwei Events im selben Haus haben denselben Anker und damit **genau dasselbe Fenster** (gleiche 9 Werte).

| Label-Kombination | anderer Kanal | gleicher Kanal | gesamt |
|---|---|---|---|
| motor_load_on + motor_load_on | 2.025 | 909 | 2.934 |
| motor_load_off + motor_load_off | 2.165 | 764 | 2.929 |
| high_load_on + high_load_on | 1.124 | 932 | 2.056 |
| high_load_off + high_load_off | 895 | 1.123 | 2.018 |
| continuous_load_on + continuous_load_on | 348 | 1.195 | 1.543 |
| continuous_load_off + continuous_load_off | 172 | 1.173 | 1.345 |
| high_load_on + motor_load_on | 1.344 | 0 | 1.344 |
| high_load_off + motor_load_off | 1.113 | 0 | 1.113 |
| continuous_load_on + motor_load_on | 869 | 0 | 869 |
| continuous_load_off + motor_load_off | 848 | 0 | 848 |
| continuous_load_on + high_load_on | 304 | 0 | 304 |
| continuous_load_off + high_load_off | 228 | 0 | 228 |
| Dreifach-Kombinationen (gleiches Label) | 150 | 45 | 195 |
| **alle** | **12.089** | **6.182** | **18.271** |

- Deutung:
  - **Gleicher Kanal** (vor allem Dauerlast, 77–87 %): Flackern um die Schwelle. Das Gerät meldet EIN, kurz AUS, wieder EIN; beide EIN-Events finden denselben Sprung im Gesamtsignal (siehe E16, Mindestdauer).
  - **Anderer Kanal, gleiches Label** (vor allem Motorlast, 69–74 %): Zwei Geräte desselben Lasttyps schalten innerhalb von ±16 s, z. B. zwei Kühlgeräte oder Wasserkocher und Toaster beim Frühstück. Bei Motorlast häufiger als zufällig zu erwarten; mögliche Ursachen (gemeinsames Anlaufen nach Stromausfall, Suche landet auf dem größeren der beiden Sprünge) nicht weiter untersucht.
  - **Unterschiedliche Labels** (immer anderer Kanal, Plausibilitätsprüfung erfüllt): Zwei Geräte verschiedener Lasttypen schalten kurz nacheinander. Das Fenster zeigt einen Sprung, hat aber zwei verschiedene Labels; mindestens eines ist falsch, und aus dem Gesamtsignal ist nicht erkennbar, welches.
- **Regel** (umgesetzt in src/preprocessing/build_event_dataset.py):
  - Gleiche Labels → **ein Fenster behalten**, die Kopien verwerfen. Das Label ist richtig, egal welches Gerät den Sprung erzeugt hat. Kopien bringen keine neue Information und würden im Training und in der Evaluation doppelt zählen.
  - Unterschiedliche Labels → **alle Fenster dieses Ankers verwerfen**, weil das richtige Label nicht bestimmbar ist.
- Für die Regel ist es egal, ob die Events aus demselben oder aus verschiedenen Kanälen stammen; entscheidend ist nur, ob die Labels übereinstimmen.
- Das zweite Event einer Kopie geht als eigenes Beispiel verloren. Das ist kein echter Verlust: Es hatte nie ein eigenes Fenster, beide Events zeigten auf denselben Sprung.
- **Ergebnis:**

| Stand | Kopien entfernt | Mehrdeutige Fenster entfernt | Fenster danach |
|---|---|---|---|
| ohne Mindestsprung | 13.484 | 10.887 | 922.111 |
| mit Mindestsprung 15 W (E20, endgültig) | 11.397 | 10.622 | 803.052 |

- Prüfung nach der Bereinigung: 0 Fenster teilen sich noch einen Anker.
- Verworfene Alternative: Bei unterschiedlichen Labels das Label des größeren Geräts behalten. Wäre oft richtig, aber nicht prüfbar; ca. 1 % der Daten zu verwerfen ist vertretbar.
- Einschränkung: Überlappende Events, deren Anker **nicht** identisch sind (z. B. zwei Sprünge 24 s auseinander im selben Fenster), werden nicht erkannt. Ihr Anteil ist unbekannt.

## E20 Mindestsprunghöhe am Anker – vorläufig: 15 W (mit eigenen Geräten bestätigt)
- Problem (aus E18): Ohne Mindestwert akzeptiert `find_anchor` jeden Sprung in passender Richtung, auch 1 W. Die Leistung im Haus schwankt aber ständig um einige Watt, sodass innerhalb von ±2 Punkten fast immer irgendein kleiner Sprung liegt. Das Fenster landet dann auf Rauschen statt auf dem Gerätesprung, trägt aber trotzdem ein Gerätelabel → falsches Label.
- Befund (Datensatz ohne Mindestsprung, nach E19, Spalte `jump_w`):

| Klasse | 10 % | 25 % | Median |
|---|---|---|---|
| high_load_on / off | ca. 580–620 W | ca. 1.150 W | ca. 1.730–1.790 W |
| motor_load_on | 30 W | 55 W | 98 W |
| motor_load_off | 3 W | 23 W | 60 W |
| continuous_load_on / off | 2 W | 6–7 W | 24–33 W |

  → Rauschanker vor allem bei Dauerlast (≥ 25 %) und Motorlast AUS (≥ 10 %).
- Anteil behaltener Fenster je Mindestsprung (src/exploration/inspect_min_jump.py, Bedingung |Sprung| ≥ Wert):

| Klasse | 5 W | 10 W | 15 W | 20 W | 30 W |
|---|---|---|---|---|---|
| continuous_load_off | 79,0 % | 66,2 % | 59,5 % | 54,4 % | 45,9 % |
| continuous_load_on | 80,5 % | 69,7 % | 63,6 % | 58,8 % | 51,8 % |
| high_load_off | 98,6 % | 97,6 % | 97,0 % | 96,5 % | 95,7 % |
| high_load_on | 97,9 % | 96,7 % | 96,0 % | 95,5 % | 94,8 % |
| motor_load_off | 88,0 % | 83,1 % | 80,3 % | 77,5 % | 70,6 % |
| motor_load_on | 97,8 % | 96,6 % | 95,9 % | 95,0 % | 90,3 % |

- **Ein Wert für alle Klassen:** Auf dem ESP32 wird zuerst ein Sprung gesucht und erst danach das Modell gefragt. Zum Zeitpunkt des Sprungs ist der Lasttyp noch unbekannt, also kann es keine Schwelle pro Lasttyp geben. Das Training nutzt dieselbe Regel wie der Betrieb (Prinzip aus E18).
- **Entscheidung: 15 W** (Sprung ≥ 15 W bzw. ≤ −15 W). Begründung:
  - entspricht der kleinsten Einschaltschwelle aus E16 (Dauerlast); kleinere Sprünge sind kaum ein Event im Sinne unserer Definition,
  - entfernt den Großteil der Rauschanker (Dauerlast 25 % bei 6–7 W),
  - Dauerlast behält ca. 25.000 Fenster pro Richtung, genug für das Training.
- Verworfene Alternative: 10 W – ca. 3.000 Dauerlast-Fenster mehr pro Richtung, aber mehr Rauschen.
- **Prüfung mit eigenen Geräten (E23):** Wasserkocher ca. 2.085 W, Fernseher ca. 45 W, Gefriergerät ca. +70 W / −51 W → alle Sprünge mindestens das Dreifache des Mindestsprungs. Nur der ursprünglich geplante Monitor (11–15 W) liegt darunter bzw. an der Grenze → wird durch den Fernseher ersetzt (E22). 15 W bleibt bestehen.
- Umsetzung: Konstante `MIN_JUMP_W = 15` in src/common/event_utils.py; `find_anchor` gibt `None` zurück, wenn der größte Anstieg < 15 W bzw. der größte Abfall > −15 W ist.
- Korrektur: Die erste Umsetzung prüfte mit `<=` statt `<` und verwarf damit auch Sprünge von genau 15 W (tatsächliches Minimum 16 W, 799.691 Fenster). Behoben; die Zahlen unten gelten für die korrigierte Version.
- **Endgültiger Datensatz: 803.052 Fenster.**

| Klasse | Events (E16) | Fenster | Anteil der Events | ohne Mindestsprung (E19) |
|---|---|---|---|---|
| motor_load_on | 372.180 | 335.017 | 90,0 % | 349.302 |
| motor_load_off | 372.062 | 277.251 | 74,5 % | 345.316 |
| high_load_on | 78.998 | 69.466 | 87,9 % | 72.366 |
| high_load_off | 79.019 | 70.722 | 89,5 % | 72.913 |
| continuous_load_on | 46.075 | 26.043 | 56,5 % | 40.926 |
| continuous_load_off | 46.082 | 24.553 | 53,3 % | 41.288 |
| **gesamt** | **994.416** | **803.052** | **80,8 %** | **922.111** |

- **Datenfluss von den Events zu den Fenstern:**

| Schritt | Anzahl |
|---|---|
| Events in den Gerätekanälen (E16) | 994.416 |
| − kein Anker (kein Sprung ≥ 15 W in ±2) | −169.133 |
| − ungültiges Fenster (Rand der Daten, Lücke) | −212 |
| = Fenster mit Anker | 825.071 |
| − Kopien (gleicher Anker, gleiches Label, E19) | −11.397 |
| − mehrdeutig (gleicher Anker, verschiedene Labels, E19) | −10.622 |
| = **endgültiger Datensatz** | **803.052** |

- Sprunghöhe am Anker im endgültigen Datensatz:

| Klasse | min | 10 % | 25 % | Median | Mittelwert | max |
|---|---|---|---|---|---|---|
| continuous_load_off | 15 W | 20 W | 32 W | 68 W | 424 W | 16.501 W |
| continuous_load_on | 15 W | 21 W | 37 W | 70 W | 471 W | 16.385 W |
| high_load_off | 15 W | 770 W | 1.200 W | 1.794 W | 1.900 W | 28.670 W |
| high_load_on | 15 W | 771 W | 1.205 W | 1.901 W | 1.944 W | 20.485 W |
| motor_load_off | 15 W | 27 W | 44 W | 77 W | 149 W | 65.622 W |
| motor_load_on | 15 W | 36 W | 60 W | 102 W | 208 W | 24.849 W |

- Versatz im endgültigen Datensatz: Anteil bei 0 gestiegen (Motorlast EIN 60,6 %, Motorlast AUS 50,7 %, Hochlast 42,5–43,1 %, Dauerlast 34,8–35,9 %) → sauberere Anker.
- **Klassenprofile des endgültigen Datensatzes** (reports/figures/class_profiles_anchored.png, mit 15 W):

| Klasse | Median bei 0 s / +8 s / +16 s | ohne Mindestsprung (E18), bei 0 s |
|---|---|---|
| high_load_on | +1.827 / +1.762 / +1.674 W | +1.751 W |
| high_load_off | −1.519 / −1.507 / −1.500 W | −1.472 W |
| motor_load_on | +100 / +88 / +82 W | +96 W |
| motor_load_off | −75 / −74 / −72 W | −62 W |
| continuous_load_on | +68 / +62 / +61 W | +29 W |
| continuous_load_off | −65 / −62 / −61 W | −24 W |

  - Dauerlast zeigt jetzt einen klaren Sprung bei 0 s (Median +68 W statt +29 W; unterer Rand des 25–75-%-Bandes ca. +30 W statt ca. +3 W) → die Rauschanker sind entfernt.
  - Der Abfall nach dem Sprung ist bei Dauerlast von ca. −30 % (29 → 20 W) auf ca. −10 % (68 → 61 W) zurückgegangen. Das stützt die Erklärung aus E18: Ein großer Teil des Abfalls war der Auswahleffekt bei Rauschankern, nicht Physik.
- Folgen und Befunde:
  - **Klassenungleichgewicht stärker:** Motorlast 76,2 %, Hochlast 17,5 %, Dauerlast 6,3 %. Muss im Training behandelt werden (Gewichtung oder Unterabtastung).
  - **Große Sprünge bei Dauerlast:** Mittelwert 420–470 W und Maximum ca. 16 kW, obwohl Fernseher und Computer nur einige zehn bis wenige hundert Watt ziehen. In diesen Fenstern schaltet gleichzeitig ein großes Gerät **ohne eigenen Kanal** (z. B. Waschmaschine, Durchlauferhitzer). Das Fenster zeigt dessen Sprung, das Label sagt aber Dauerlast → falsches Label. Anteil noch nicht gezählt (Median ca. 70 W, also vermutlich gering). Zusammenhang mit E21.
  - **Ausreißer im Gesamtsignal:** Sprünge bis 65.622 W sind physikalisch nicht möglich (britischer Hausanschluss ca. 23 kW) → Messfehler. Selten; bei der Normalisierung im Training berücksichtigen (z. B. Begrenzen).
- Offen: Anteil der Dauerlast-Fenster mit unplausibel großem Sprung zählen.

## E21 Sprünge ohne passendes Gerät („andere") – fest: Sicherheitsschwelle (B), Klasse „andere" (A) als optionale Erweiterung
- Problem: Auf dem ESP32 wird **jeder** Sprung ≥ 15 W an das Modell gegeben, auch Sprünge von Geräten, die zu keiner unserer Klassen gehören (Waschmaschine, Licht, Föhn), und Rauschen. Das Modell kennt aber nur 6 Klassen und ordnet jeden Sprung einer davon zu → Fehlalarme (N6b: höchstens 2 pro Tag).
- Varianten:
  - 7. Klasse „andere": Fenster an Sprüngen ≥ 15 W im Gesamtsignal, bei denen in keinem gelabelten Kanal ein Event in ±2 Punkten liegt.
  - Schwelle auf die Sicherheit des Modells: Meldung nur, wenn die höchste Klassenwahrscheinlichkeit über einem Grenzwert liegt.
  - Kombination aus beidem.
- Zu beachten: In REFIT haben nicht alle Geräte eines Hauses einen eigenen Kanal. Ein Sprung ohne gelabeltes Event kann also auch von einem unserer Lasttypen stammen, der nur nicht gemessen wurde.
- Zusammenhang mit den Anforderungen: F2 sieht bereits eine Klasse „unbekannt" vor.
- **Entscheidung (13.12.2026):**
  - **B umsetzen:** Liegt die höchste Klassenwahrscheinlichkeit unter einer Schwelle t, wird „unbekannt" gemeldet (erfüllt F2). t wird auf der Validierung gewählt.
  - **A als geplante Erweiterung:** nur wenn der Zeitplan es erlaubt; Entscheidung bis 20.12.2026 (dann im Evaluationsprotokoll vermerkt).
  - Begründung: B braucht keinen neuen Datensatz (ca. 10 Zeilen Code), A kostet ca. 1 Tag und erzeugt falsche Labels, weil REFIT-Häuser Geräte unserer Lasttypen ohne eigenen Kanal haben. Ohne Zeitgrenze wäre A + B die beste Lösung.
  - Für den Praxistest reicht B voraussichtlich: Hinter der Messsteckdose hängen nur die drei Testgeräte, fremde Sprünge sind selten.
  - Schwäche von B: Modelle sind auch bei unbekannten Eingaben oft sehr sicher → nicht jeder fremde Sprung wird abgefangen. Im Kapitel Grenzen nennen.

- **Nachtrag 21.12.2026:** Variante A wird umgesetzt (nicht gestrichen). Reihenfolge: zuerst B (Pflicht), dann A; was bis 31.12. nicht fertig ist, im Januar.

## E22 Dauerlast im Praxistest: Fernseher statt Monitor – fest (eigene Wahl, im Treffen mit Prof. Rodner kurz erwähnen)
- Ausgangslage: Exposé und E2 sehen einen Monitor als Dauerlast-Gerät im Praxistest vor.
- **Messung Monitor** (allein an der Shelly, src/measurement/measure_shelly_rate.py, je 300 s):
  - normaler Betrieb: 10,9–11,1 W,
  - 100 % Helligkeit, weißes Bild: 15,2–15,4 W,
  - Standby: unter 1 W.
- Problem: Der Sprung liegt unter bzw. genau an der Mindestsprunghöhe von 15 W (E20). Im realen Aufbau überlagern kleine Schwankungen anderer Geräte den Sprung → keine zuverlässige Erkennung. Zudem liegt er weit unter den typischen Dauerlast-Sprüngen in REFIT (Median ca. 70 W, E20); das Modell hätte solche Sprünge kaum gelernt.
- Verworfene Alternative: Mindestsprung auf 10 W senken – ein Sprung von 11–15 W läge nur knapp darüber, und bei kleinen Sprüngen war der Rauschanteil in REFIT hoch (E20).
- **Messung Fernseher** (allein an der Shelly, Fire-TV-Stick an separater Steckdose, 295 Abfragen, 5 Schaltvorgänge mit der Fernbedienung, data/raw/tv.csv):
  - an: ca. 45–47 W,
  - Standby: 0,0 W (unter der Anzeigeauflösung der Shelly),
  - **Sprung ca. 45 W**, das Dreifache des Mindestsprungs,
  - Übergang dauert 1–3 s, liegt also meist innerhalb eines 8-s-Rasterfachs.
  - Ein EIN/AUS-Wechsel von nur ca. 7 s (12:41:09–12:41:16) war ein absichtliches kurzes Ein- und Ausschalten. Zeigt: Vorgänge kürzer als ein Rasterabstand können im 8-s-Raster verschwinden (E7).
- Vorteil: Fernseher sind in REFIT die häufigste Quelle der Dauerlast-Events (E15) → der Praxistest prüft einen Lasttyp, den das Modell tatsächlich gelernt hat.
- **Vorschlag:** Im Praxistest ersetzt der Fernseher den Monitor als Dauerlast-Gerät.
- Folgen für den Messaufbau:
  - Fire-TV-Stick an separater Steckdose (nicht hinter der Messsteckdose).
  - HDMI-CEC des Fire-TV-Sticks kann den Fernseher selbst ein- und ausschalten → CEC im Fernseher ausschalten oder nur mit der Fernbedienung schalten und jeden Vorgang protokollieren.
  - „Quick Start"/„Instant On" ausschalten, sonst höherer Standby und kleinerer Sprung.
  - Bildquelle und Helligkeit während des Praxistests konstant halten (Leistung hängt von der Bildhelligkeit ab).
- Gerät: **LG 43LX310C** (Modell 43LX310C-ZA, gebaut 06/2016), Typenschild 60 W (Höchstwert, AC 100–240 V, 1,0 A); gemessen 45–47 W.
- Bei Zustimmung: „Monitor" ersetzen in E2, Anforderungen R4 und im Exposé-Bezug.

## E23 Messung der Testgeräte – Befund (11.12.2026)
- Jedes Gerät allein an der Shelly, 1 Abfrage pro Sekunde (src/measurement/measure_shelly_rate.py), Rohdaten in data/raw/ (nicht in Git).

| Gerät | Lasttyp | an | aus/Standby | Sprung EIN / AUS | Dauer eines Vorgangs | Datei |
|---|---|---|---|---|---|---|
| Wasserkocher (Tristar PD-9056W, Nennleistung 2.200 W) | Hochlast | ca. 2.085 W (2.077–2.096 W) | 0 W | ca. +2.085 W / −2.078 W | ca. 1 min 50 s bis zum Abschalten | kettle.csv |
| Fernseher (LG 43LX310C, Typenschild 60 W) | Dauerlast | ca. 45–47 W | 0 W | ca. +45 W / −46 W | manuell | tv.csv |
| Monitor (verworfen) | Dauerlast | 11 W (max. 15,3 W) | < 1 W | ca. +11–15 W | manuell | – (überschrieben) |
| Gefriergerät (Bomann-Truhe) | Motorlast | ca. 69 W nach dem Start, fällt auf ca. 51 W | 0 W | ca. +70 W / −51 W | EIN ≥ 30 min bzw. 5,5 min, AUS 14,5 min bzw. ≥ 10 min | freezer.csv |

- **Vergleich mit REFIT (E20, Median der Sprunghöhe):** Hochlast EIN 1.901 W (Wasserkocher 2.085 W ✓), Motorlast EIN 102 W / AUS 77 W (Gefriergerät 70 / 51 W, gleiche Größenordnung ✓), Dauerlast EIN 70 W (Fernseher 45 W, im unteren Bereich, aber deutlich über 15 W ✓).
- **Befunde:**
  - **Anlaufspitze des Kompressors:** Beim Einschalten zieht das Gefriergerät für ca. 2 s ca. 772 W, danach ca. 70 W. Fragt der ESP32 im 8-s-Raster zufällig in diesen 2 s ab (Wahrscheinlichkeit ca. 2/8), sieht das Fenster einen Sprung von ca. 770 W statt 70 W – ähnlich einer Hochlast. Mögliche Fehlklassifikation; in REFIT (Abtastung 6–8 s) kommt dasselbe vermutlich vor. In der Evaluation prüfen.
  - **Abfall während des Laufs:** Die Kompressorleistung sinkt während eines Zyklus von ca. 69 auf ca. 51 W → bestätigt die physikalische Ursache des leichten Abfalls nach dem Sprung im Klassenprofil (E18) und die kleineren AUS- als EIN-Sprünge bei Motorlast.
  - **Ähnliche Sprunghöhe von Fernseher und Gefriergerät:** ca. 45 W vs. ca. 70 W. Mit nur 2 Punkten nach dem Sprung (E12) muss das Modell beide vor allem über Höhe und die ersten Sekunden unterscheiden. Passt zur Überschneidung in REFIT (Dauerlast-Median 70 W, Motorlast-Median 102 W). Verwechslung Dauerlast ↔ Motorlast ist als häufigster Fehler zu erwarten; Zusammenhang mit dem E12-Experiment (n = 1–4).
  - **Ausschalten:** Wasserkocher, Fernseher und Gefriergerät schalten in einem Schritt (innerhalb 1–2 s) ab; kein mehrstufiges Ausschalten wie beim REFIT-Wasserkocher (E16).
  - **Gefriergerät ohne Abtauheizung:** keine längeren Spitzen von mehreren hundert Watt beobachtet.
  - Der zweite Kompressorlauf war mit 5,5 min deutlich kürzer als der erste (≥ 30 min); Ursache nicht sicher geklärt (möglicherweise wurde der Deckel geöffnet; nicht protokolliert). Für die Messung unerheblich. Folge für den Praxistest: Deckelöffnungen des Gefriergeräts mit protokollieren, weil sie den Kompressortakt verändern.
- **Messstörung:** Während der Gefriergerät-Messung ca. 3 min ohne Antwort der Shelly (E8).

## E24 Regeln für Training und Evaluation – fest (Details: evaluationsprotokoll.md)
- Aufteilung nach Häusern: Training 1, 2, 5, 6, 9, 10, 11, 12, 15, 16, 17, 18, 20; Validierung 3, 4, 13; Test 7, 8, 19, 21. Auswahl nur nach Klassenanteilen (Test ≈ 20 %, Validierung ≈ 15 % jeder Klasse); Häuser ohne alle Klassen (1, 16, 10) ins Training.
- Testhäuser nur einmal am Ende; alle Einstellungen auf der Validierung.
- Normalisierung: Mittelwert der 6 Punkte vor dem Sprung abziehen, durch festen Faktor aus dem Training teilen; Ausreißer mit Grenze aus dem Training begrenzen.
- Klassenungleichgewicht: gewichtete Verlustfunktion (Gewicht ~ 1 / Klassenhäufigkeit).
- Hauptmetrik Macro-F1; Baseline: Regel auf Sprunghöhe und Richtung.
- Hyperparametersuche: 20 zufällige Versuche je Modelltyp aus festem Suchraum; nur Modelle, die N3b erfüllen; ausgewählte Variante mit 3 Seeds.
- E12: n = 3 oder 4 nur bei mindestens 3 Prozentpunkten Macro-F1 Gewinn gegenüber n = 2.

## E25 ML-Framework: TensorFlow/Keras + TFLite Micro (esp-tflite-micro) + ESP-IDF – fest (13.12.2026)
- Training auf dem PC mit TensorFlow/Keras 2.22 (unterstützt Python 3.14 offiziell, eigene venv nutzt 3.14). Umwandlung in INT8-`.tflite`; auf dem ESP32-S3 TFLite Micro über die offizielle Espressif-Komponente `esp-tflite-micro` (1.4.3, ESP-IDF 5.1–6.0, mit ESP-NN-Optimierung für den S3).
- Alternativen:
  - **PyTorch + ExecuTorch** (Espressif-Backend mit ESP-NN): sogar auf demselben Board (DevKitC-1 N16R8) geprüft, aber laut Espressif-Komponente noch Prototyp/Vorabversion → zu hohes Risiko bei 18 Tagen Projektzeit. Verworfen.
  - **Edge Impulse:** Web-Plattform, wenig Kontrolle über eigene Modellarchitekturen (Tiny Transformer), schlechter reproduzierbar im eigenen Repo (N10). Verworfen.
  - **emlearn:** nur klassische Verfahren (Bäume, lineare Modelle), keine LSTM/TCN/Transformer → erfüllt den Modellvergleich nicht. Verworfen (ggf. für die Baseline denkbar).
- Bekannter Nachteil: TensorFlow ist seit Version 2.22 (09.12.2026) im Wartungsmodus (keine neuen Funktionen). Für die Projektdauer unkritisch; Versionen werden in requirements.txt festgehalten.
- Risiko: Nicht alle Operationen (LSTM, Attention/LayerNorm im Transformer) werden von TFLite Micro in INT8 unterstützt → Smoke-Test vor dem Bau der Trainings-Pipeline.
- **Ergebnis Smoke-Test (13.12.2026, src/training/smoke_test_tflite.py, TF 2.22.0, reine INT8-Umwandlung, Dummy-Modelle mit Zufallsgewichten):**

| Modell | Variante | Umwandlung | Größe | Operationen | Lauf im TFLite-Micro-Interpreter (PC) |
|---|---|---|---|---|---|
| LSTM | variable Batchgröße | **fehlgeschlagen** (`TensorListReserve` braucht feste Form) | – | – | – |
| LSTM | `batch_size=1` | **Absturz** des Konverters (Segmentation fault) | – | – | – |
| LSTM | `batch_size=1`, `unroll=True` | OK | 36,1 KB | ADD, FULLY_CONNECTED, LOGISTIC, MUL, RESHAPE, SOFTMAX, SPLIT, TANH, UNPACK | OK |
| TCN | `batch_size=1` | OK | 6,0 KB | CONV_2D, FULLY_CONNECTED, MEAN, PAD, RESHAPE, SOFTMAX | OK |
| Transformer | `batch_size=1` | OK | 11,0 KB | ADD, BATCH_MATMUL, DEQUANTIZE, FULLY_CONNECTED, MEAN, MUL, QUANTIZE, RESHAPE, RSQRT, SOFTMAX, SQUARE, SQUARED_DIFFERENCE, SUB, TRANSPOSE | OK |

  - Folgerungen: (1) Für die Umwandlung immer feste Batchgröße 1 (entspricht dem Betrieb: ein Fenster pro Sprung); variable Batchgröße erzeugt zusätzliche Form-Operationen (SHAPE, GATHER, PACK, SPACE_TO_BATCH_ND). (2) LSTM nur „ausgerollt“ (`unroll=True`, 9 Schritte → 9 Kopien der Zellrechnung; daher größer). (3) Im Transformer rechnet die LayerNormalization einen Teil in Gleitkomma (DEQUANTIZE → SQUARE → QUANTIZE); läuft, Laufzeit auf dem ESP32 prüfen.
  - Prüfung mit dem Python-Paket `tflite-micro` (Referenz-Kernels von TFLite Micro, Linux): alle drei umgewandelten Modelle laufen. Auf dem ESP32 selbst noch zu bestätigen (Woche 1, 19.–20.12.).

## E26 Referenzverfahren (Baseline): Entscheidungsbaum auf der Sprunghöhe – Ergebnis auf der Validierung (14.12.2026)
- Umsetzung: src/training/baseline.py. Ein Merkmal: vorzeichenbehafteter Sprung am Anker (X[:, 6] − X[:, 5]). `DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0)`, trainiert auf den Trainingshäusern, bewertet auf den Validierungshäusern (Test bleibt geschlossen, E24).
- Gelernte Regeln (Schwellen in W):

| Sprung | Klasse |
|---|---|
| ≤ −537,5 | high_load_off |
| −537,5 … −34,5 | motor_load_off |
| −34,5 … 0 | continuous_load_off |
| 0 … 67,5 | continuous_load_on |
| 67,5 … 609,5 | motor_load_on |
| > 609,5 | high_load_on |

  (Die dritte Ebene des Baums teilt Hochlast noch bei ±2.600 W, ohne die Klasse zu ändern.)
- **Ergebnis (Validierung): Macro-F1 = 0,665**, Accuracy 0,824.

| Klasse | Precision | Recall | F1 |
|---|---|---|---|
| continuous_load_off | 0,199 | 0,228 | 0,213 |
| continuous_load_on | 0,192 | 0,424 | 0,264 |
| high_load_off | 0,861 | 0,927 | 0,893 |
| high_load_on | 0,789 | 0,928 | 0,853 |
| motor_load_off | 0,914 | 0,884 | 0,899 |
| motor_load_on | 0,939 | 0,810 | 0,870 |

- Befunde:
  - EIN und AUS werden nie verwechselt (Vorzeichen des Sprungs).
  - Hochlast gut trennbar (F1 0,85–0,89).
  - **Dauerlast ↔ Motorlast ist das Hauptproblem:** Precision Dauerlast ca. 0,2 (z. B. 6.753 motor_load_on als continuous_load_on). Bestätigt die Erwartung aus E23: Die Sprunghöhen überschneiden sich, ein einzelnes Merkmal reicht nicht.
  - 2.307 motor_load_on als high_load_on: vermutlich Anlaufspitzen von Kompressoren (E23) oder große Motoren.
  - Die gelernten Schwellen sind für EIN und AUS verschieden (67,5 vs. −34,5 W), passend zu den kleineren AUS-Sprüngen bei Motorlast (E18, E23).
  - Folge für den Praxistest: Mit diesen Regeln würde der Fernseher (EIN +45 W) richtig erkannt, beim Ausschalten (−46 W) aber als Motorlast; das Gefriergerät (EIN ca. +70 W) liegt knapp über der Grenze 67,5 W. Die Modelle müssen die Form des Fensters nutzen, nicht nur die Höhe.
- **Zielwert für die Modelle (N4): Macro-F1 > 0,665 auf der Validierung**; endgültiger Vergleich auf dem Test (einmal am Ende).

## E27 Normalisierung mit Log-Stauchung (wegen INT8) – fest (16.12.2026)
- Problem (vor dem Training festgestellt, Trainingsdaten): Nach Abzug der Grundlast liegen die Werte zwischen wenigen Watt (Dauerlast) und mehreren Kilowatt (Hochlast); 99,9-%-Wert der Beträge 4.092 W, 99,99 % 8.127 W. Bei linearer Skalierung auf [−1, 1] entspricht eine INT8-Stufe (1/127) ca. **32 W**. Dann:
  - 58 % der Dauerlast-Sprünge sind kleiner als 3 Stufen, der Median-Sprung der Dauerlast liegt bei **2,2 Stufen**,
  - der Fernseher (45 W) wäre 1,4 Stufen groß, der Mindestsprung 15 W weniger als eine Stufe.
  → Das INT8-Modell auf dem ESP32 könnte Dauerlast kaum noch sehen (N5).
- **Lösung:** Nach Abzug der Grundlast `x' = sign(x) · ln(1 + |x| / 10 W)`, dann durch den 99,9-%-Wert von |x'| im Training teilen (6,02) und auf [−1, 1] begrenzen. Kleine Sprünge werden gespreizt, große gestaucht:

| Sprung | INT8-Stufen linear | INT8-Stufen mit Log-Stauchung |
|---|---|---|
| 15 W | 0,5 | 19 |
| 45 W (Fernseher) | 1,4 | 36 |
| 70 W | 2,2 | 44 |
| 100 W | 3,1 | 51 |
| 2.000 W | 62 | 112 |

- Weitere Vorteile: Ausreißer (Messfehler bis 65 kW) werden ohne eigene Regel begrenzt; die Reihenfolge der Werte bleibt erhalten (Funktion ist streng monoton).
- Auf dem ESP32: eine `logf`-Berechnung pro Wert (9 pro Fenster), vernachlässigbar.
- Parameter (10 W, Faktor aus dem Training) werden im Code als Konstanten gespeichert und auf dem ESP32 identisch verwendet. Die Baseline (E26) nutzt Rohwerte und ist davon nicht betroffen.
- Verworfene Alternative: lineare Skalierung (siehe oben); Skalierung pro Fenster auf dessen eigenen Höchstwert (würde die absolute Sprunghöhe zerstören, die zur Unterscheidung der Lasttypen nötig ist).
- Im Evaluationsprotokoll als v3 eingetragen (Änderung vor dem Training, keine Ergebnisse gesehen).

## E28 Erste TCN-Trainings (Vorversuche, Validierung) – Befund (17.12.2026)
- Umsetzung: src/training/data.py (Laden, Labels 0–5, Normalisierung E27, Klassengewichte), src/training/train.py (ein Lauf). TCN: 2 × Conv1D (16 Filter, Kern 3, kausal, Dilation 1 und 2), Flatten, Dense(6). 1.718 Parameter. Adam 0,001, Batch 512, EarlyStopping auf val_loss, Seed 0. Ca. 3 s pro Epoche auf dem Laptop.
- `Flatten` statt `GlobalAveragePooling1D`: Mittelwert über die 9 Zeitpunkte würde die Lage des Sprungs im Fenster verwischen; Flatten erhält, welcher Wert zu welchem Zeitpunkt gehört.

| Lauf | Klassengewichte | Epochen | Macro-F1 (val) | F1 cont_off / cont_on | F1 motor_off / motor_on |
|---|---|---|---|---|---|
| Baseline (E26) | ausgeglichen | – | 0,665 | 0,213 / 0,264 | 0,899 / 0,870 |
| TCN 1 | 1 / Häufigkeit | 30 (nicht ausgelernt) | 0,673 | 0,256 / 0,344 | 0,806 / 0,880 |
| TCN 2 | 1 / Häufigkeit | 113 (EarlyStopping, patience 5) | 0,677 | 0,255 / 0,357 | 0,803 / 0,890 |
| TCN 3 | keine | (EarlyStopping) | 0,620 | 0,003 / 0,057 | 0,931 / 0,941 |
| TCN 4 | (1 / Häufigkeit)^0,5 | 59 (EarlyStopping) | 0,653 | 0,105 / 0,184 | 0,921 / 0,936 |

- Befunde:
  - Längeres Training (30 → 113 Epochen) bringt nur +0,004 → nicht der begrenzende Faktor.
  - **Mit Gewichten** meldet das Modell zu oft Dauerlast: 10.273 motor_load_off als continuous_load_off, 6.452 motor_load_on als continuous_load_on (Precision Dauerlast 0,16–0,26, Recall 0,58–0,59).
  - **Ohne Gewichte** erkennt es Dauerlast praktisch gar nicht mehr (Recall 0,001 / 0,031), Macro-F1 sinkt auf 0,620 → die Gewichte helfen dem Macro-F1, die Regel aus E24 bleibt.
  - Gewichtsstärke α (Gewicht = (1 / Häufigkeit)^α): α = 0 → 0,620, α = 0,5 → 0,653, α = 1 → 0,677. Die volle Gewichtung ist am besten; die Regel aus E24 bleibt unverändert (α = 1), α wird nicht in die Suche aufgenommen.
  - Deutung: In den 9 Werten unterscheiden sich Dauerlast und Motorlast für dieses kleine Modell kaum. Je nach Gewichtung verschiebt es nur die Grenze zwischen beiden (viele Fehlalarme oder fast keine Erkennung). Das TCN liegt damit kaum über der Baseline, die nur die Sprunghöhe nutzt.
- Noch zu prüfen (vor der Schlussfolgerung „Information reicht nicht"): mehr Punkte nach dem Sprung (E12), größere Modelle und andere Lernraten (Suche, E24).

## E29 Modellarchitekturen und Suchraum – fest vor dem Start der Suche (18.12.2026)
- Umsetzung: src/training/models.py (Baupläne), src/training/search.py (Suche). Fensterlänge 9 (n = 2, E12). Für die Umwandlung wird dasselbe Modell mit `batch_size=1` gebaut und die Gewichte übertragen (E25).
- **TCN:** 2 × Conv1D (kausal, Dilation 1 und 2, ReLU) → Flatten → Dense(6, Softmax).
- **LSTM:** 1 oder 2 LSTM-Schichten (`unroll=True`, nötig für TFLite Micro, E25) → Dense(6).
- **Tiny Transformer:** Dense(d_model) je Zeitpunkt → gelernte Positionsvektoren (eigene Schicht `PositionEmbedding`, im Modell nur eine Addition) → Multi-Head-Self-Attention + Residual + LayerNorm → Feed-Forward (2·d_model, ReLU, d_model) + Residual + LayerNorm → Flatten → Dense(6). Positionsvektoren nötig, weil Attention sonst nicht weiß, welcher Wert vor und welcher nach dem Sprung liegt.
- **Suchraum** (alle Kombinationen, mit Seed 0 gemischt, die ersten 20 je Modelltyp):

| Modell | Parameter | Werte | Kombinationen |
|---|---|---|---|
| TCN | filters / kernel_size | 8, 16, 32, 64 / 2, 3, 5 | 36 |
| LSTM | units / num_layers | 8, 16, 32, 64 / 1, 2 | 24 |
| Transformer | d_model / num_heads | 8, 16, 32 / 1, 2, 4 | 27 |
| alle | learning_rate | 0,003 / 0,001 / 0,0003 | (in den Zahlen oben enthalten) |

- Für alle Versuche gleich: Adam, Batch 512, höchstens 200 Epochen, EarlyStopping (val_loss, patience 5, beste Gewichte), volle Klassengewichte, Seed 0 für den Start. Auswahl nach Macro-F1 auf der Validierung.
- Größe (N3b): Die größten Varianten jedes Typs wurden vorab nach INT8 umgewandelt und im TFLite-Micro-Interpreter (PC) ausgeführt: TCN 64/5 = 32 KB, LSTM 64 × 2 = 135 KB, Transformer 32/4 = 32 KB → **alle Varianten weit unter 1 MB**, N3b schränkt die Suche nicht ein. Tensor Arena wird für die ausgewählten Modelle auf dem ESP32 gemessen.

## E30 Ergebnis der Suche (18.12.2026, Validierung)
- Je Modelltyp 20 Versuche aus dem Suchraum E29, drei Suchen parallel auf dem Laptop (Rechenzeit TCN 2,2 h, LSTM 2,8 h, Transformer 2,2 h). Rohdaten: reports/search_tcn.csv, search_lstm.csv, search_transformer.csv.

| Modell | bester Versuch | Parameter | Macro-F1 (val) | Spanne über alle 20 Versuche |
|---|---|---|---|---|
| Baseline (E26) | Baum Tiefe 3 auf der Sprunghöhe | – | 0,665 | – |
| **TCN** | filters 32, kernel 2, lr 0,003 | 3.910 | **0,685** | 0,660 – 0,685 |
| **Transformer** | d_model 32, 1 Kopf, lr 0,003 | 10.630 | **0,684** | 0,662 – 0,684 |
| **LSTM** | 8 Einheiten, 2 Schichten, lr 0,001 | 918 | **0,672** | 0,655 – 0,672 |

- Befunde:
  - Alle drei Modelltypen landen bei **0,67–0,69**, also nur **1–2 Prozentpunkte über der Baseline**. Die Architektur und die Größe (598 bis 50.310 Parameter) ändern daran wenig.
  - Die besten Modelle sind klein (TCN 3.910, LSTM 918 Parameter); größere Modelle bringen nichts.
  - Sehr kleine Varianten (8 Filter bzw. 8 Einheiten mit 1 Schicht) und die kleinste Lernrate liegen meist hinten.
  - Zusammen mit E12 (mehr Punkte nach dem Sprung helfen nicht) und E28 (Gewichte verschieben nur die Grenze) spricht das dafür, dass die **Information im 9-Punkte-Fenster des Gesamtsignals** die Trennung Dauerlast ↔ Motorlast begrenzt, nicht das Modell. Für die Arbeit ein zentraler, ehrlich zu berichtender Befund.
- Nächster Schritt (E24): beste Variante je Typ mit 3 Seeds (src/training/final_train.py), dann einmal Test, INT8-Umwandlung.

## E31 Endtraining mit 3 Seeds (18.12.2026, Validierung)
- Beste Variante je Typ aus E30, Seeds 0, 1, 2, sonst gleiche Einstellungen (src/training/final_train.py). Rohdaten: reports/final_val_tcn.csv, final_val_lstm.csv, final_val_transformer.csv. Modelle: models/<typ>_seed<k>.keras (nicht im Git).

| Modell | Parameter | Seed 0 | Seed 1 | Seed 2 | **Mittelwert ± Std.** | Epochen |
|---|---|---|---|---|---|---|
| Baseline (E26) | – | – | – | – | 0,665 | – |
| TCN | 3.910 | 0,685 | 0,678 | 0,679 | **0,681 ± 0,004** | 29 / 10 / 14 |
| Transformer | 10.630 | 0,684 | 0,683 | 0,677 | **0,681 ± 0,004** | 34 / 22 / 17 |
| LSTM | 918 | 0,672 | 0,661 | 0,669 | **0,667 ± 0,006** | 68 / 31 / 59 |

- F1 je Klasse (Mittel über Seeds, gerundet): Dauerlast AUS/EIN 0,24–0,25 / 0,34–0,36; Hochlast 0,86–0,89; Motorlast 0,79–0,84 (AUS) und 0,87–0,90 (EIN). Gleiches Muster bei allen drei Typen.
- Befunde:
  - TCN und Transformer sind **gleich gut** (Unterschied 0,000 bei Streuung 0,004). Das LSTM liegt 1,4 Prozentpunkte darunter und nur 0,2 über der Baseline.
  - Die Streuung über die Seeds (0,004–0,006) ist so groß wie die Unterschiede innerhalb der Suche → kleine Unterschiede aus E30 nicht überbewerten.
  - Die Dauerlast bleibt der Engpass (F1 ≈ 0,24–0,36), siehe E30.
- Weiteres Vorgehen:
  - **Test (einmal):** alle drei Typen mit allen 3 Seeds + Baseline (Mittelwert ± Std., Evaluationsprotokoll Abschnitt 8).
  - ~~**INT8 und ESP32:** alle drei Typen (je Seed 0) für Größe und Laufzeit.~~ **Überholt durch E35** (nur ein Modell). Für den Praxistest wird bei gleichem Macro-F1 das Modell mit der **kleineren Laufzeit auf dem ESP32** gewählt; Erwartung: TCN (weniger Parameter). Entscheidung nach der Laufzeitmessung.

## E32 Toolchain für den ESP32: ESP-IDF v5.5.7 – fest (18.12.2026)
- Installiert über den ESP-IDF Installation Manager (EIM v0.23.4, „Easy Installation") nach C:\esp\v5.5.7, VS-Code-Erweiterung ESP-IDF v2.3.0.
- Angeboten: v6.1.1, v6.0.3, v5.5.7, v5.5.6, v5.4.5, v5.3.6. Gewählt **v5.5.7** (neueste 5.x-Version) statt v6.1.1:
  - esp-tflite-micro ist mit ESP-IDF 5.x lange erprobt; v6 bringt Änderungen an Treibern und Build, die bis zum Projektende (31.12.) ein unnötiges Risiko sind.
  - Für die Arbeit wird keine Funktion aus v6 gebraucht.
- Für die Testhardware-Angabe (Evaluationsprotokoll Abschnitt 5) notieren: ESP-IDF v5.5.7, Compiler-Version und esp-tflite-micro-Version beim ersten Build ablesen.

## E33 Testergebnis – einmalige Auswertung (21.12.2026)
- Skript src/training/evaluate_test.py, vorher auf der Validierung geprüft (alle 10 Werte identisch mit E26/E31), Skript vor dem Testlauf committet. Testhäuser 7, 8, 19, 21 (159.761 Fenster). Rohdaten: reports/test_results.csv, reports/test_confusion_<modell>.csv (Seed 0).

| Modell | Seed 0 | Seed 1 | Seed 2 | **Macro-F1 Test (Mittel ± Std.)** | Validierung (E31) | Abstand zur Baseline (Test) |
|---|---|---|---|---|---|---|
| Baseline | 0,605 | – | – | **0,605** | 0,665 | – |
| Transformer | 0,647 | 0,645 | 0,640 | **0,644 ± 0,004** | 0,681 | +3,9 pp |
| TCN | 0,643 | 0,630 | 0,640 | **0,637 ± 0,007** | 0,681 | +3,3 pp |
| LSTM | 0,631 | 0,618 | 0,634 | **0,628 ± 0,008** | 0,667 | +2,3 pp |

- F1 je Klasse (Mittel über Seeds, Test): Dauerlast AUS/EIN 0,21–0,23 / 0,30–0,31; Hochlast 0,83–0,84 / 0,81–0,83; Motorlast 0,78–0,82 / 0,83–0,86. Baseline: Dauerlast 0,24 / 0,20, Motorlast 0,85 / 0,73.
- Verwechslungsmatrix TCN (Seed 0, Zeile = wahr, Spalte = vorhergesagt):

| wahr \ vorhergesagt | Dauer AUS | Dauer EIN | Hoch AUS | Hoch EIN | Motor AUS | Motor EIN |
|---|---|---|---|---|---|---|
| Dauerlast AUS | **2.334** | 0 | 464 | 0 | 1.965 | 0 |
| Dauerlast EIN | 32 | **3.368** | 0 | 490 | 1 | 1.099 |
| Hochlast AUS | 641 | 2 | **13.275** | 0 | 114 | 0 |
| Hochlast EIN | 33 | 402 | 0 | **13.104** | 0 | 205 |
| Motorlast AUS | 12.284 | 5 | 3.563 | 0 | **38.487** | 0 |
| Motorlast EIN | 72 | 14.107 | 1 | 4.030 | 6 | **49.677** |

- Befunde:
  - **Alle Werte liegen unter der Validierung:** Modelle ca. 4 Prozentpunkte (3,7–4,4), Baseline sogar 6,0 (0,665 → 0,605; Korrektur 27.12.: hier stand vorher „bei allen gleich ca. 4“) → die Testhäuser sind schwieriger. Ein Überanpassen der Modelle an die Validierung ist nicht erkennbar (dann müsste ihr Vorsprung vor der Baseline schrumpfen, er wächst aber).
  - **Der Vorsprung vor der Baseline ist auf dem Test größer** (Transformer +3,9 pp statt +1,6 pp auf der Validierung): Die Modelle übertragen sich besser auf neue Häuser als feste Schwellen auf die Sprunghöhe.
  - **Reihenfolge Transformer > TCN > LSTM**, aber die Unterschiede liegen im Bereich der Streuung (TCN-Seeds 0,630–0,643, Transformer 0,640–0,647). Mit 3 Seeds ist der Transformer nicht sicher besser als der TCN; das LSTM ist in beiden Auswertungen am schwächsten.
  - **Richtung (EIN/AUS) praktisch fehlerfrei** (≈ 0,1 % der Fenster).
  - **Hauptfehler: Motorlast als Dauerlast** (TCN: 26.391 von 122.229 Motorlast-Fenstern = 22 %). Weil Motorlast ≈ 12-mal häufiger ist als Dauerlast, sinkt dadurch die Precision der Dauerlast auf 0,15–0,20, obwohl ihr Recall bei 0,49–0,68 liegt.
  - **Motorlast als Hochlast: 6 %** (7.593 Fenster) → passt zur Anlaufspitze des Kompressors (E23), im Praxistest prüfen.
- Auswahl für den ESP32 bleibt wie in E31 geplant: alle drei Typen (Seed 0) für Größe und Laufzeit; für den Praxistest bei praktisch gleichem Macro-F1 das schnellere Modell aus TCN und Transformer.

## E34 Ergebnisse des Treffens mit Prof. Rodner (21.12.2026)
- **Gliederung:** freie Wahl (Lynx entscheidet). Entwurf aus gliederung.md gilt als Grundlage.
- **Aufgabe 2 (Profil-Anomalieerkennung):** umsetzen, danach Ergebnis mit Prof. Rodner besprechen.
- **Kernbefund** (Information im 9-Punkte-Fenster begrenzt, nicht das Modell): als Ergebnis in Ordnung. Hinweis von Prof. Rodner: Wenn das Ziel bessere Modelle sind, kann man **mehr Daten ins Training** nehmen und prüfen, ob die Ergebnisse besser werden.
  - Umsetzung geplant als **Lernkurve** (Training mit 3 / 6 / 10 / 13 Trainingshäusern, Bewertung auf der Validierung, Test bleibt unberührt): steigt die Kurve bei 13 Häusern noch, bringen mehr Daten etwas; ist sie flach, stützt das den Kernbefund. Modell: das in E35 gewählte.
- **Anzahl der Modelle:** nicht zu viel Zeit in das Trainieren vieler Modelle stecken (Korrektur 26.12.: „alle drei auf dem ESP32 messen“ wurde **nicht** bestätigt) → nur **ein** Modell geht auf den ESP32, siehe E35.
- Nicht besprochen: Klasse „andere" (E21 A, bleibt wie am 21.12. entschieden), Seitenzahl, Eigenständigkeitserklärung (Standardversion „KI kennzeichnungspflichtig“ laut Vorgaben).

## E35 Ein Modell für INT8, ESP32 und Praxistest: Tiny Transformer – fest (26.12.2026)
- Nach E34 wird nur **ein** Modell umgewandelt und auf dem ESP32 gemessen (Zeit für Firmware und Praxistest).
- **Regel: höchster mittlerer Macro-F1 auf der Validierung (3 Seeds, E31)** – Auswahl nur auf der Validierung, der Test bestätigt nur.

| Modell | Val (Mittel, 4 Stellen) | Test (Mittel) | Parameter |
|---|---|---|---|
| **Transformer** | **0,6813** | **0,644** | 10.630 |
| TCN | 0,6807 | 0,637 | 3.910 |
| LSTM | 0,6672 | 0,628 | 918 |

- Transformer und TCN liegen auf der Validierung innerhalb der Streuung (± 0,004); nach der Regel gewinnt der Transformer knapp, der Test zeigt dieselbe Reihenfolge.
- Größe kein Hindernis: größte Transformer-Variante im Smoke-Test 32 KB INT8 (Grenze 1 MB, N3b).
- **Rückfallebene:** Scheitert der Transformer auf dem ESP32 (nicht unterstützte Operation, Laufzeit über N2 oder Tensor Arena über 256 KB), wird der TCN genommen (gleiche Validierungsleistung, kleiner).
- Eingesetzt wird **Seed 0** (models/transformer_seed0.keras; Val 0,684, Test 0,647) – fest gewählt vor der INT8-Umwandlung, nicht nach dem Testwert.
- Lernkurve (E34) dann ebenfalls mit dem Transformer.

## E36 Lernkurve „mehr Trainingsdaten“ (26.12.2026, Validierung)
- Skript src/training/learning_curve.py, Modell aus E35 (Transformer d_model 32, 1 Kopf, lr 0,003), 3 / 6 / 10 / 13 Trainingshäuser, 3 Seeds (jeder Seed zieht eine andere, verschachtelte Häuserauswahl; die 3 Häuser enthalten immer alle 6 Klassen). Bewertung immer auf denselben Validierungshäusern 3, 4, 13; Test unberührt. Rohdaten: reports/learning_curve_transformer.csv.
- Kontrolle: bei 13 Häusern exakt dieselben Werte wie E31 (0,6843 / 0,6825 / 0,6771) → gleiche Daten, Seeds wirken.

| Häuser | Fenster (ca.) | Seed 0 | Seed 1 | Seed 2 | **Mittel ± Std.** | Zuwachs |
|---|---|---|---|---|---|---|
| 3 | 89.000–138.000 | 0,648 | 0,619 | 0,631 | **0,633 ± 0,015** | – |
| 6 | 194.000–248.000 | 0,682 | 0,655 | 0,619 | **0,652 ± 0,032** | +1,9 pp |
| 10 | 385.000–446.000 | 0,662 | 0,671 | 0,675 | **0,669 ± 0,007** | +1,7 pp |
| 13 | 528.589 | 0,684 | 0,683 | 0,677 | **0,681 ± 0,004** | +1,2 pp |

- Befunde:
  - **Die Kurve steigt noch, aber flacher** (Zuwachs je Schritt 1,9 → 1,7 → 1,2 pp). Mehr Häuser bringen voraussichtlich noch etwas, aber nur in der Größenordnung von ≈ 1 pp – kein Sprung, der die Trennung Dauerlast ↔ Motorlast lösen würde (vgl. E30).
  - **Die Streuung schrumpft mit mehr Häusern** (± 0,032 bei 6 → ± 0,004 bei 13): Mit wenigen Häusern hängt das Ergebnis stark davon ab, *welche* Häuser es sind.
  - **Einzelne Seeds wären irreführend:** Seed 0 allein zeigt 6 Häuser fast so gut wie 13 (0,682 vs. 0,684), Seed 2 allein zeigt 6 schlechter als 3 (0,619 vs. 0,631). Erst das Mittel über 3 Seeds zeigt den steigenden Verlauf → 3 Seeds waren nötig.
- **Entscheidung:** kein Neutraining mit Training + Validierung (16 Häuser). Erwarteter Gewinn ≈ 0,5–1 pp, dafür keine Validierung mehr für EarlyStopping und ein zweiter Testlauf nötig. → Es wird models/transformer_seed0.keras komprimiert (E35). Für die Arbeit: Antwort auf die Anregung von Prof. Rodner (E34) und Ausblick („mehr bzw. vielfältigere Häuser bringen kleine Gewinne“).

## E37 INT8-Umwandlung: Transformer verfehlt N5 → TCN geht auf den ESP32 (26.12.2026)
- Skript src/training/convert_int8.py (Batch-1-Modell mit kopierten Gewichten, 1.000 echte Trainingsfenster als repräsentative Daten, reines INT8 inkl. Ein- und Ausgabe). Bewertung auf dem Test, nur zur Messung des Quantisierungsverlusts (Evaluationsprotokoll Abschnitt 4), Seed 0, keine Auswahl. Rohdaten: reports/int8_<modell>.csv.

| Modell (Seed 0) | Größe INT8 | Macro-F1 Gleitkomma | Macro-F1 INT8 | Verlust | gleiche Vorhersage | N5 (≤ 3 pp) |
|---|---|---|---|---|---|---|
| **TCN** | **10,2 KB** | 0,6426 | **0,6442** | **−0,16 pp** | 98,1 % | **erfüllt** |
| Transformer | 31,2 KB | 0,6470 | 0,4446 | 20,25 pp | 59,1 % | verfehlt |
| LSTM | 67,4 KB | 0,6305 | 0,5834 | 4,71 pp | 88,0 % | verfehlt |

- Kontrolle: Gleitkomma-Werte = test_results.csv (Seed 0); das Batch-1-Modell gibt dieselben Wahrscheinlichkeiten wie das trainierte Modell (max. Abweichung 3·10⁻⁷) → kein Fehler beim Kopieren der Gewichte.
- Ursache beim Transformer (QuantizationDebugger): die **LayerNormalization** wird in viele Einzeloperationen zerlegt; ein Zwischenwert (Mittelwert der zentrierten Werte, ≈ 0) bekommt eine winzige INT8-Skala, und im zweiten Block liegen die Aktivationen in einem großen Bereich (eine INT8-Stufe ≈ 1,8). Versuch ohne Neutraining: LayerNorm mathematisch gleich, aber ohne diesen Zwischenwert → INT8 0,51 statt 0,44, also immer noch ≈ 13 pp Verlust. 16-Bit-Aktivierungen (16x8) werden für diese Operationen vom Converter nicht unterstützt.
- **Entscheidung (Rückfallebene aus E35):** Der **TCN** geht auf den ESP32 und in den Praxistest. Er ist auf der Validierung gleich gut (0,6807 vs. 0,6813), verliert durch INT8 nichts, und das INT8-Modell ist auf dem Test sogar so gut wie der Transformer in Gleitkomma (0,644 vs. 0,647).
- Rettung des Transformers nur mit quantisierungsbewusstem Training oder anderer Normalisierung → Neutraining, nicht im Zeitrahmen (E34: nicht zu viel Zeit in viele Modelle) → Ausblick.
- **Für die Arbeit wichtig:** Die Eignung für INT8 ist ein eigenes Vergleichskriterium. Nach Gleitkomma-Macro-F1 liegen Transformer und TCN gleichauf, nach dem Einsatz auf dem Mikrocontroller ist nur der TCN brauchbar. Das stützt die Wahl der Faltungsarchitektur für den ESP32.
- Firmware-Datei: firmware/main/model_data.h (TCN, 10.456 Byte, scale 6,016588, Eingabe-Skala 0,00784314, Nullpunkt −1).

## E38 TCN auf dem ESP32-S3: Benchmark (26.12.2026)
- Programm firmware/benchmark (ESP-IDF-Projekt, main/main.cc); Modell und Testfenster aus src/training/convert_int8.py (firmware/model/model_data.h, test_vectors.h); Normalisierung in C: firmware/common/preprocess.h (gleiche Rechnung wie data.py, E27).
- **Testhardware und Versionen (Evaluationsprotokoll Abschnitt 5):** ESP32-S3-DevKitC-1 N16R8, Chip-Revision v0.2, 2 Kerne, **240 MHz**, Flash 16 MB XMC (ID 0x207018) im DIO-Modus mit 80 MHz; ESP-IDF **v5.5.7**, Compiler **GCC 14.4.0**, **esp-tflite-micro 1.4.4**, esp-nn 1.6.0 (dependencies.lock), Compiler-Optimierung „Performance“.
- **Ressourcen (N3a, N3b):** Modell im Flash **10.456 Byte**; Tensor Arena genutzt **4.924 Byte** (reserviert 32 KB); freier Heap im Betrieb 351.760 Byte. → Grenzen 1 MB Flash und 256 KB Arena weit unterschritten.
- **Gleiches Verhalten wie auf dem PC (Abschnitt 4):** 1.000 feste Testfenster (Seed 0) als rohe Watt-Werte; der ESP32 normalisiert selbst.
  - Normalisierung: **0 von 1.000** Fenstern weichen vom PC ab (bitgleiche INT8-Eingaben).
  - Vorhersage: **998 von 1.000 gleich (99,8 %)**. Ziel war 100 %; die 2 Abweichungen kommen wahrscheinlich von unterschiedlicher Rundung der INT8-Zwischenschritte (PC: TFLite-Interpreter, ESP32: TFLite Micro mit ESP-NN-Kernels) bei Fenstern nahe einer Klassengrenze. In der Arbeit so berichten.
- **Laufzeit (Vorgabe Prof. Rodner):** 1 Aufwärmlauf nicht gezählt, danach 100 Läufe.

| Messung | Median | 25. Perzentil | 75. Perzentil | Min | Max |
|---|---|---|---|---|---|
| Inferenz | **8,871 ms** | 8,870 ms | 8,871 ms | 8,856 ms | 8,875 ms |
| Normalisierung + Inferenz | **8,964 ms** | 8,955 ms | 8,967 ms | 8,936 ms | 8,985 ms |

  → N2 (< 1 s pro neuem Messwert) mit Faktor > 100 erfüllt; die Normalisierung kostet nur ≈ 0,1 ms.
  - Anmerkung: ≈ 20.000 Multiplikationen in 8,9 ms ist langsam für 240 MHz; vermutlich läuft die zweite Faltung (Dilation 2) über den Referenz-Kernel statt über ESP-NN. Für N2 unerheblich → nur Ausblick.
- **Probleme unterwegs (für Kapitel Implementierung):**
  1. Task-Watchdog meldete sich während der 1.000-Fenster-Prüfung (≈ 9 s ohne Pause) → alle 100 Fenster kurze Pause (`vTaskDelay(1)`), außerhalb der Zeitmessung.
  2. **Bootloader-Neustartschleife** „failed when running XMC startup flow“: Der Flash-Chip des Boards (XMC, RDID 0x207018) fehlt in der Liste bekannter XMC-Chips von ESP-IDF 5.5.7 (`is_xmc_chip_strict` in bootloader_flash.c kennt nur die Typen 0x40, 0x41, 0x50). Mit XMC-Unterstützung lief der Startablauf und der Chip wurde danach abgelehnt, ohne XMC-Unterstützung meldete der Bootloader „XMC chip detected while support disabled“ – beide Wege enden im Neustart. **Lösung:** eigene Bootloader-Komponente firmware/benchmark/bootloader_components/xmc_fix, die per Linker-Option `--wrap` den Aufruf `bootloader_flash_xmc_startup()` abfängt und nur für genau diese Chip-ID den Startablauf überspringt (wie ESP-IDF es für bekannte XMC-Chips tut); ESP-IDF selbst bleibt unverändert. Im Log: „xmc_fix: flash 207018: known chip of this board, XMC startup flow skipped“.

## E39 Firmware für den Praxistest und Start des Praxistests (27.12.2026)
- Programm firmware/app (ESP-IDF v5.5.7, gleiche Hardware und Einstellungen wie E38, Bootloader-Korrektur xmc_fix übernommen). Einstellungen in firmware/app/main/config.h, WLAN-Daten in secrets.h (in .gitignore; Vorlage secrets.h.example).
- **Ablauf (gleiche Regeln wie im Training):**
  1. Shelly 1 (192.168.178.83, Summe der Mehrfachsteckdose) jede Sekunde lokal abfragen (`/rpc/Switch.GetStatus?id=0`, Feld `apower`, Timeout 400 ms) – E8, N8a.
  2. 8-s-Raster: letzter Wert pro Fach; fehlt ein Wert, letzten gültigen Wert bis 15 Fächer (2 min) weiterführen, danach Lücke – E6, E7.
  3. Sprung ≥ 15 W zwischen zwei Rasterpunkten → Kandidat; 2 Punkte warten; kommt in dieser Zeit ein größerer Sprung, wird er zum Anker – E12, E18, E20. Fenster 6 + Anker + 2, Fenster mit Lücke werden verworfen; kein zweites Event innerhalb des Fensters eines gemeldeten Events.
  4. Normalisierung wie data.py (preprocess.h, bitgleich laut E38) → INT8-TCN → Klasse und höchste Wahrscheinlichkeit.
  5. Schwelle „unbekannt“ (E21 B) vorerst 0 (alles wird gemeldet); die Wahrscheinlichkeit wird immer gespeichert → Schwelle später auf der Validierung wählen und auf die Praxisdaten anwenden.
- **Grundwahrheit (Evaluationsprotokoll Abschnitt 7):**
  - Gefriertruhe automatisch: Shelly 2 (192.168.178.87) direkt vor der Truhe, wird ebenfalls jede Sekunde abgefragt (Spalte freezer_w in grid.csv, ohne Lückenfüllung).
  - Wasserkocher, Fernseher, Deckel der Truhe: Knöpfe auf der Webseite → truth.csv (Uhrzeit des Tippens).
- **Mitschrift im Flash** (SPIFFS, 4 MB): events.csv (Ankerzeit, Meldezeit, Klasse, Wahrscheinlichkeit, Sprung, 9 Fensterwerte), grid.csv (jeder Rasterpunkt: Summe und Truhe), truth.csv. Alle über die Webseite herunterladbar. Uhrzeit per NTP von der FRITZ!Box (fritz.box), Ersatz pool.ntp.org.
- **Webseite** http://192.168.178.86/ (lokal): aktuelle Leistung, Liste der Schaltvorgänge auf Deutsch, Knöpfe für die Grundwahrheit; Aktualisierung alle 4 s (Polling).
- Erster Probelauf vor dem Test (27.12., 10:48): Kompressorstart der Truhe als **Motorlast EIN (84 %, +66 W)** erkannt; 808 Shelly-Abfragen ohne Fehler.
- Vorbereitung: Relais der zweiten Shelly war nach dem Einrichten aus (Truhe ohne Strom) → eingeschaltet; Einschaltverhalten beider Shellys auf „an“ (`initial_state: on`), damit nach Stromausfall alles wieder läuft; feste IPs in der FRITZ!Box für beide Shellys und den ESP32.
- Erster Lauf ab 27.12.2026, ≈ 11:55 (nach `erase-flash`, leere Log-Dateien), ESP32 noch am USB des PCs; Probe Wasserkocher 12:02/12:03: **Hochlast EIN (88 %, +1.309 W) und Hochlast AUS (93 %, −2.035 W)** richtig, Anker 1–2 s nach dem Knopfdruck, gemeldet 16 s nach dem Anker (≈ 18 s nach dem Schalten, N1 ≤ 30 s erfüllt). Diese beiden Events bleiben in den Daten.
- **Offizieller Start des Praxistests: 27.12.2026, 12:14:31** – ESP32 auf ein USB-Netzteil an einer eigenen Wandsteckdose umgesteckt (nicht hinter Shelly 1; Powerbank verworfen, weil sie bei ≈ 0,5–0,75 W Dauerlast nur ≈ 2 Tage hält und sich bei kleinem Strom oft abschaltet). Neustart erkennbar in grid.csv (uptime springt auf 9 s), Lücke nur ein Rasterpunkt (14 s). Startzustand: Gefriertruhe am Netz (schaltet selbst), Wasserkocher und Fernseher aus. Geplante Dauer 5–7 Tage (bis ≈ 1.–3.1.2027). Beim Start: 14 Abfragen ohne Fehler, Summe 1,4 W, Truhe 0,0 W (Kompressor aus).
- **Typenschild des Gefriergeräts** (Foto 27.12.2026): Bomann GB 7246 weiß, „Gefrierbox“, Artikel-Nr. 772460, 220–240 V, 50 Hz, Stromaufnahme 0,6 A, Kältemittel R600a (22 g), Klimaklasse SN, N, ST, T, Schutzklasse I.
- **Temperaturregler (Stufe 1–5) bleibt während des Praxistests unverändert:** Der Thermostat schaltet den Kompressor nur ein und aus; die Stufe ändert die Laufzeiten, nicht die Sprunghöhe (gemessen ≈ +68 / −52 W). Eine höhere Stufe würde die Erkennung des Lasttyps also nicht verbessern, aber die Versuchsbedingungen mitten im Test ändern.
- **Fehleingabe in truth.csv (notiert am 30.12.2026, vor der Auswertung):** Der Eintrag tv_off vom 30.12. 15:05:42 zählt nicht als Schaltvorgang. Begründung aus der Messung: Der Fernseher ging um 11:38:54 aus (24,3 → 1,4 W), und die Leiste stand davor (14:13) und danach (15:29) bei 1,4 W Grundlast, ohne Fernseher-Sprung dazwischen. Von Lynx am 30.12. als Versehen bestätigt (gegen 15 Uhr falschen Knopf gedrückt). Die Rohdatei wird nicht geändert; der Ausschluss steht im Auswertungsskript.

## E40 Sicherheitsschwelle „unbekannt“ (E21 B, F2) – fest (27.12.2026)
- Modell: genau das INT8-Modell auf dem ESP32 (models/tcn_seed0_int8.tflite, E37/E38); Wahrscheinlichkeit = dequantisierte INT8-Ausgabe (Schrittweite 1/256), wie auf dem Gerät. Skript src/training/threshold.py; Rohdaten reports/threshold_val.csv, reports/threshold_result.csv, Abbildung reports/figures/threshold_curve.png.
- **Regel, vor dem Lauf festgelegt:** t = größte Schwelle (Raster 0,01), bei der auf der **Validierung** mindestens **90 %** der Fenster noch mit einer Klasse gemeldet werden (höchstens 10 % „unbekannt“). Begründung: F1 verlangt eine Meldung je Schaltvorgang; „unbekannt“ soll die Ausnahme bleiben. Die Testhäuser werden danach nur einmal für das gewählte t ausgewertet (keine zweite Wahl).
- **Gewählt: t = 0,55.**

| Teil | Schwelle | Abdeckung | Macro-F1 der gemeldeten Fenster |
|---|---|---|---|
| Validierung | ohne (0) | 100 % | 0,686 |
| Validierung | 0,55 | 91,1 % | **0,711** (+2,5 pp) |
| Test | ohne (0) | 100 % | 0,644 |
| Test | 0,55 | 89,4 % | **0,676** (+3,1 pp) |

- Anteil „unbekannt“ je wahrer Klasse (Test, t = 0,55): Dauerlast AUS 21,5 %, Dauerlast EIN 17,1 %, Motorlast AUS 12,2 %, Motorlast EIN 10,9 %, Hochlast AUS 3,6 %, Hochlast EIN 4,6 % → unsicher sind vor allem die schwer trennbaren Klassen; Hochlast wird fast immer sicher gemeldet.
- Kurve über t (Validierung): Macro-F1 der gemeldeten Fenster steigt bis t ≈ 0,80 (0,762 bei 52 % Abdeckung) und fällt danach wieder (zu wenige Fenster).
- **Praxistest:** Firmware läuft weiter mit Schwelle 0 (kein Neuflashen, keine Unterbrechung); die Wahrscheinlichkeit jedes Events steht in events.csv → t = 0,55 wird bei der Auswertung angewendet (Ergebnis mit und ohne Schwelle berichten). Nach dem Test CONF_THRESHOLD = 0,55 in firmware/app/main/config.h setzen.

## E41 Aufgabe 2: Datensatz und Ergebnisse auf der Validierung (28.12.2026)
- Regeln vorher festgelegt: Evaluationsprotokoll v4, Abschnitt 6. Skripte: src/preprocessing/build_profile_dataset.py, src/anomaly/ (profile_data.py, models.py, train_autoencoder.py, train_classifier.py, evaluate_anomaly.py).
- **Annotationen:** REFIT_anomalies.csv enthält 337 Einträge, davon 260 sicher (S), in 18 Häusern – auch in Validierung (59) und Test (21). Die Aufteilung aus Aufgabe 1 bleibt.
- **Daten (Lauf auf dem Laptop, alle 13 Trainingshäuser):** Training 478.468 Fenster (8.638 mit Anomalie, 1,81 %), Validierung 429.827 Fenster (7.429 mit Anomalie, 1,73 %). Für die Modelle jedes dritte normale Trainingsfenster (wegen der Rechenzeit). Normalisierungsskala: 5,624333.

| Verfahren | PR-AUC (Validierung) | ROC-AUC |
|---|---|---|
| Zufall | 0,017 | 0,50 |
| Autoencoder (latent 4 / 8 / 16) * | 0,012 | 0,35–0,36 |
| Z-Score (N6a) | 0,026 | 0,63 |
| Laufzeitgrenze (≥ 30 W ohne Pause) | 0,082 | 0,83 |
| TCN überwacht, alle Anomaliefenster (Seed 0) | 0,106 | 0,87 |
| **TCN überwacht, höchstens 1 Tag je Anomalie (3 Seeds)** | **0,145 ± 0,027** (0,142 / 0,120 / 0,174) | 0,85 |
| dasselbe TCN als INT8 (3 Seeds) | 0,135 ± 0,013 (0,128 / 0,128 / 0,150) | 0,85 |

  \* Vorabrechnung ohne Haus 5 (27.12.). Für die Arbeit auf dem Laptop wiederholen. Erste TCN-Zahlen ohne Haus 5: 0,144 ± 0,046.
- **Autoencoder gescheitert (schlechter als Zufall):** Die typische Anomalie ist ein Kompressor, der ohne Pause läuft – eine fast gerade Linie. Sie lässt sich leichter rekonstruieren als das normale Ein und Aus, der Fehler ist also gerade bei Anomalien klein. Nachgeprüft am 29.12. (latent 8, Seed 0, Validierung): Median des Rekonstruktionsfehlers bei Anomalien 0,0003, bei normalen Fenstern 0,0016 (5-mal so groß); bei normalen Fenstern wächst er mit der Zahl der Schaltvorgänge (0 Sprünge > 30 W: 0,00002; 1: 0,0010; ab 4: 0,0053). Der Fehler misst also eher, wie unruhig ein Fenster ist, als ob es auffällig ist. Deshalb gilt der vorab festgelegte Ersatz: überwachtes TCN.
- **Höchstens 48 Trainingsfenster (1 Tag) je Anomalie:** Eine einzige Anomalie in Haus 10 dauert 96 Tage und stellt 6.721 der 8.638 Anomaliefenster. Mit der Grenze bleiben 2.788. Auf der Validierung besser (0,142 gegen 0,106, Seed 0).
- **N6a auf der Validierung erfüllt:** TCN über dem Z-Score, mit allen 3 Seeds, auch als INT8. Einschränkung: Das frühe Stoppen nutzt ebenfalls die Validierung, die Werte sind also eher optimistisch → der Test entscheidet.
- **Hinweise bei höchstens 2 falschen pro Tag und Leiste im Mittel (N6b), gefundene Anomalie-Abschnitte von 71** (71 statt 59, weil Datenlücken eine Anomalie teilen):

| Verfahren | gefunden | falsche Hinweise pro Tag (Mittel) | schlechteste Leiste |
|---|---|---|---|
| Z-Score | 50 | 1,95 | 2,4 |
| Laufzeitgrenze (65 min) | **71** | 1,96 | 3,2 |
| TCN Gleitkomma (Seed 0 / 1 / 2) | 68 / 67 / 68 | 1,95 / 1,94 / 1,98 | 6,2 / 4,7 / 4,9 |
| TCN INT8 (Seed 0 / 1 / 2) | 68 / 67 / 60 | 1,93 / 1,89 / 1,88 | 6,3 / 4,7 / 4,1 |

  → Das TCN ordnet die Fenster besser (PR-AUC), die einfache Laufzeitgrenze findet aber mehr Abschnitte und ist gleichmäßiger über die Leisten. Beides wird berichtet.
- **INT8:** ≈ 13 KB, Verlust 1,5 / −0,8 / 2,4 Prozentpunkte PR-AUC (Lauf auf dem Laptop, 29.12., reports/anomaly_val_results.csv), weiter über der Laufzeitgrenze (0,082). Das Ergebnis hängt spürbar von den Kalibrierfenstern ab: Mit 1.000 anderen Zufallsfenstern (Probelauf ohne Haus 5) ergaben dieselben Modelle 0,127 / 0,102 / 0,141. In der Vorprüfung ohne Haus 5 hatte ein Seed die Hälfte verloren; das tritt mit den endgültigen Modellen nicht mehr auf, die Ursache wurde nicht geklärt. Andere Kalibrierdaten (halb Anomalien) oder Ausgabe ohne Sigmoid waren nicht durchgehend besser → einfachste Variante (1.000 zufällige Trainingsfenster).
- **Modell für den ESP32:** Seed 2, siehe E43. Danach Test (einmal). Testhäuser bisher nicht angesehen.

## E42 Zwischenbefund Praxistest: kleine Sprünge werden als Motorlast gemeldet (29.12.2026, keine Änderung)
- Anlass: Fernseher AUS am 29.12.2026, 10:09 (Sprung −22,9 W, 24,3 → 1,4 W) wurde als **Motorlast AUS (72 %)** gemeldet. Das INT8-Modell liefert am PC für dieses Fenster denselben Wert (0,72) → kein Fehler der Firmware.
- **Im Code gibt es keine Watt-Grenze je Klasse für die Vorhersage.** Es gibt nur: Mindestsprung 15 W am Gesamtsignal (MIN_JUMP_W, für alle Klassen, E20) und die Einschaltschwelle 30 W am **Gerätekanal** (ON_THRESHOLD_W, nur für die Labels beim Bau des Datensatzes, E16). Den Lasttyp entscheidet allein das gelernte Modell.
- **Ursache in den REFIT-Trainingsdaten:** Sprünge von 20–30 W sind meist Motorlast: EIN 10.801 von 12.687 (85 %), AUS 17.978 von 20.488 (88 %). Von den 21.148 Trainingsfenstern, die dem Fernseher-Fenster fast gleichen (größte Abweichung < 0,35 nach der Log-Stauchung), sind 20.239 Motorlast AUS (96 %), 898 Dauerlast AUS. Auch mit Klassengewichten bleibt Motorlast AUS etwa doppelt so schwer.
- **Geprüfte Alternative (nur Validierung):** Regel „Motorlast mit Sprung < 30 W → Dauerlast“: Macro-F1 0,686 → 0,685, also kein Gewinn. Grund: 82 % der Motorlast-Meldungen unter 30 W sind dort wirklich Motorlast. → Regel nicht übernommen.
- **Zwischenstand Fernseher (27.12. bis 29.12., vorläufig, von Hand zugeordnet):** 19 Schaltvorgänge: 7 richtig (Dauerlast), 9 als Motorlast gemeldet, 3 ohne eigene Meldung (Sprung zu dicht an einem anderen: zweimal wurde ein größerer Sprung im Wartefenster der Anker, einmal die Sperre nach dem letzten Event). Endgültige Auswertung mit Skript nach Ende des Praxistests.
- Der Fernseher hat zwei Niveaus: ≈ 47 W und ≈ 24 W. Die Schwelle t = 0,55 (E40) hilft hier kaum, weil das Modell sich sicher ist (0,59 bis 0,86).
- **Ergänzung 30.12.2026 (Beobachtung im Betrieb): Standby des Fernsehers.** Geht der Fernseher in den Standby, fällt die Leistung von ≈ 47 auf ≈ 24 W (Sprung ≈ −20 W). Bisher 5-mal (28.12. 21:29, 29.12. 01:51 und 20:11, 30.12. 19:46 und 23:06), jedes Mal als Motorlast AUS gemeldet (0,65–0,74). Auch das Ausschalten aus dem Standby (24 → 1,4 W) wurde 3 von 3 Mal so gemeldet (0,72). Die Schwelle t = 0,55 fängt das nicht ab.
- **Umgang in der Auswertung:** Das Protokoll bleibt unverändert. Am 28.12. gibt es dazu einen Eintrag (tv_off, 21:29:07), dieser Wechsel zählt als Schaltvorgang. Die 4 anderen haben keinen Eintrag in truth.csv und zählen deshalb als Fehlmeldungen. Sie werden zusätzlich als eigene Gruppe ausgewiesen.
- **Idee für den Ausblick:** Gerätezustand mitführen. „Motorlast AUS“ ist unplausibel, wenn vorher kein Motor lief (bei 4 der 5 Wechsel stand die Leiste nur auf ≈ 47 W, das Gefriergerät lief nicht).

## E43 Aufgabe 2: Modell für den ESP32 – fest, vor dem Test (29.12.2026)
- **Gewählt: überwachtes TCN, höchstens 1 Tag je Anomalie, Seed 2, INT8** (models/anomaly_tcn_int8_seed2.tflite, 13.112 Byte).
- **Regel:** höchste PR-AUC des INT8-Modells auf der Validierung, weil PR-AUC die vorher festgelegte Hauptmetrik ist (Evaluationsprotokoll Abschnitt 6).

| INT8-Modell | PR-AUC | gefunden (von 71) | falsche Hinweise pro Tag |
|---|---|---|---|
| Seed 0 | 0,128 | 68 | 1,93 |
| Seed 1 | 0,128 | 67 | 1,89 |
| **Seed 2** | **0,150** | 60 | 1,88 |

- **Bekannter Nachteil:** Seed 2 findet als INT8 bei der Schwelle für N6b weniger Abschnitte als Seed 0. Wird so berichtet, die Regel wird nicht nachträglich geändert.
- **Schwelle für Hinweise: 0,9102** (aus der Validierung).
- Auf dem Test werden trotzdem alle Verfahren und alle 3 Seeds einmal ausgewertet. Das Testergebnis ändert diese Wahl nicht.

## E44 Aufgabe 2: Ergebnis auf dem Test (einmal ausgewertet, 30.12.2026)
- Skript: src/anomaly/evaluate_anomaly.py test; Rohdaten: reports/anomaly_test_results.csv. Testhäuser 7, 8, 19, 21: 487.362 Fenster, nur 0,14 % mit Anomalie, 21 Anomalie-Abschnitte. Schwellen unverändert aus der Validierung.

| Verfahren | PR-AUC | ROC-AUC | gefunden (von 21) | falsche Hinweise pro Tag (Mittel) | schlechteste Leiste |
|---|---|---|---|---|---|
| Zufall | 0,0014 | 0,50 | – | – | – |
| Z-Score | 0,003 | 0,74 | 12 | 1,91 | 2,31 |
| Laufzeitgrenze (65 min) | 0,073 | 0,93 | **21** | 1,49 | 1,85 |
| TCN Gleitkomma (3 Seeds) | 0,075 ± 0,023 (0,054 / 0,070 / 0,100) | 0,96 | 20 / 20 / 20 | 0,53 / 0,53 / 0,58 | 1,69 / 1,60 / 1,66 |
| TCN INT8 (3 Seeds) | 0,071 ± 0,015 (0,056 / 0,070 / 0,087) | 0,96 | 20 / 20 / 20 | 0,54 / 0,51 / 0,59 | 1,70 / 1,55 / 1,67 |
| **davon Modell für den ESP32 (INT8, Seed 2, E43)** | **0,087** | 0,96 | **20** | **0,59** | 1,67 |

- **N6a erfüllt:** Jedes TCN, auch als INT8, liegt deutlich über dem Z-Score.
- **N6b erfüllt:** im Mittel und auch auf der schlechtesten Leiste unter 2 falschen Hinweisen pro Tag (die Schwelle stammt aus der Validierung).
- **Gegen die Laufzeitgrenze kein klarer Sieger in der PR-AUC:** 0,075 ± 0,023 gegen 0,073. Bei den Schwellen aus der Validierung meldet das TCN aber nur etwa ein Drittel der falschen Hinweise (0,51–0,59 gegen 1,49 pro Tag) und findet dafür einen Abschnitt weniger (20 gegen 21). Vorsicht: Beide Verfahren arbeiten auf dem Test an verschiedenen Punkten; mit einer höheren Laufzeitgrenze gäbe es auch dort weniger falsche Hinweise.
- **PR-AUC von Validierung und Test nicht direkt vergleichen:** Das Zufallsniveau ist verschieden (1,73 % gegen 0,14 % Anomalien). Gemessen am Zufall ist das TCN auf dem Test besser (≈ 50-fach gegen ≈ 8-fach).
- **Schwäche:** Haus 8, Kanal 1 gelingt keinem Verfahren (PR-AUC höchstens 0,006).
- Nur 21 Abschnitte: Ein Abschnitt entspricht ≈ 5 Prozentpunkten, kleine Unterschiede nicht überbewerten.
- Ein zweiter Start des Skripts wurde von der eingebauten Sperre abgebrochen; das Ergebnis stammt aus genau einem Lauf. Modell und Schwelle bleiben unverändert (E43).

## E45 Firmware für Aufgabe 2 (30.12.2026, gebaut, noch nicht auf dem Gerät)
- **Ablauf:** 8-s-Raster wie bisher → alle 60 s Mittelwert der 7–8 Rasterpunkte → letzte 60 Minuten → Normalisierung wie profile_data.py → INT8-TCN (Seed 2, E43) → **Anomalie-Score jede Minute (F3)**. Nach einem Start oder einer Lücke > 2 min werden erst wieder 60 vollständige Minuten gesammelt.
- **Hinweis (F4) wird nur alle 10 Minuten entschieden**, nicht jede Minute. Grund: Auf der Validierung und dem Test lagen die Fenster 10 min auseinander, und die Schwelle für N6b (≤ 2 falsche Hinweise pro Tag) gilt genau dafür. Bei einer Entscheidung pro Minute könnte der Score öfter um die Schwelle pendeln und mehr Hinweise auslösen.
- **Schwelle 0,91:** Der Score hat 256 Stufen (1/256); die gewählte Stufe ist 233/256 = 0,91016, in den Tabellen gerundet 0,9102. Im Code steht 0,91, weil 0,9102 genau diese Stufe ausschließen würde.
- **Hinweistext** nennt eine statistische Auffälligkeit, keine Fehlerdiagnose (Anforderungen, Kontext). Zusätzlich angezeigt und gespeichert: Minuten ohne Pause mit ≥ 30 W (Vergleichsverfahren Laufzeitgrenze).
- **Neue Dateien:** src/anomaly/export_firmware.py (schreibt firmware/model/anomaly_model_data.h), firmware/common/anomaly_profile.h (Minutenwerte, Fenster, Normalisierung; ohne ESP32-Funktionen, daher auf dem PC testbar). Geändert: firmware/app/main/main.cc, config.h (auch CONF_THRESHOLD = 0,55 nach E40). Neue Mitschrift anomaly.csv.
- **Prüfung auf dem PC mit demselben C++-Code:**
  - Normalisierung: 20.000 Validierungsfenster, 0 Abweichungen gegenüber Python.
  - 60 Tage aus Haus 3 (Validierung) Punkt für Punkt durchgespielt: 8.356 Fenster, Alarm-Entscheidung immer gleich (90 Alarme auf beiden Seiten). Die Minutengrenzen liegen auf dem ESP32 um bis zu 8 s anders, Score-Unterschied im 95. Perzentil 1/256.
  - TFLite Micro gegen TFLite, 2.000 Fenster: 97,6 % identischer Score, größter Unterschied 2/256, Alarm immer gleich.
- **Build:** ESP-IDF v5.5.7, esp-tflite-micro 1.4.4, esp-nn 1.6.0, ohne Fehler; Programm 1,10 MB von 2 MB. Tensor Arena für Modell 2: 32 KB reserviert, auf dem PC 6.800 Byte genutzt (Wert auf dem ESP32 folgt).
- **Offen:** Flashen erst nach Ende des Praxistests, vorher alle CSV-Dateien sichern. Danach Laufzeit beider Modelle auf dem Gerät messen (N2, Median, erster Lauf ausgeschlossen) und einen künstlichen Anomalietest machen. F6 (Leistungsverlauf) und F7 (Anzeige bei Verbindungsausfall) fehlen noch.

## E46 Grenze des Ansatzes: zwei Schaltvorgänge kurz hintereinander (30.12.2026, keine Änderung)
- **Unproblematisch:** Ein anderes Gerät **läuft schon** und bleibt gleich. Die Grundlast wird abgezogen (E27). Beispiel 30.12. 23:09: Wasserkocher EIN bei ≈ 24 W Grundlast richtig erkannt (0,82).
- **Problematisch:** Zwei Geräte **schalten** innerhalb eines Fensters (9 Punkte, 72 s). Drei Ursachen:
  1. Fast gleichzeitig (derselbe Rasterpunkt, 8 s): Im Gesamtsignal gibt es nur einen Sprung, die Summe. Das ist mit einer Messstelle nicht direkt zu trennen.
  2. Innerhalb der Wartezeit (2 Punkte, 16 s): Der größere Sprung wird zum Anker, der kleinere wird nicht gemeldet. Beispiel 28.12. 20:26: Fernseher EIN (+45 W), 16 s später Gefriergerät EIN (+861 W) → nur eine Meldung, Motorlast EIN.
  3. Der frühere Sprung liegt noch in den 6 Punkten davor: Die Grundlast ist dann ein Mischwert und das Fenster sieht für das Modell anders aus.
- **Messung (Validierung, TCN INT8 Seed 0):** Fenster mit einem zweiten Sprung ≥ 15 W (auch durch dasselbe Gerät) gegen saubere Fenster:

| Fenster | Anzahl | Macro-F1 | Accuracy |
|---|---|---|---|
| sauber | 55.053 (48 %) | 0,726 | 94,3 % |
| zweiter Sprung im Fenster | 59.649 (52 %) | 0,618 | 68,0 % |

- **Auswertung Praxistest:** Protokoll unverändert, nicht gemeldete Vorgänge zählen als verpasst. Zusätzlich werden saubere und überlappende Schaltvorgänge getrennt ausgewiesen.
- **Ausblick:** feineres Raster (die Shelly liefert 1 Wert pro Sekunde), eigene Behandlung überlappender Sprünge, Gerätezustand mitführen (E42).

## E47 Praxistest: Auswertungsskript und Zwischenstand nach 3,5 Tagen (30.12.2026, vorläufig)
- Skript: src/practical_test/evaluate_practical_test.py, Regeln nach Evaluationsprotokoll Abschnitt 7 (gleiche Richtung, Meldung 0–30 s nach dem Schalten, jede Meldung höchstens einmal). Bei mehreren Möglichkeiten zählt die zeitlich nächste, unabhängig vom gemeldeten Lasttyp.
- **Wahrheit Truhe:** Shelly 2, Übergang über 30 W (wie ON_THRESHOLD_W in REFIT). **Wasserkocher und Fernseher:** Knöpfe.
- **Regel für Fehleingaben:** Ein Knopfdruck zählt nur, wenn sich die Leistung der Leiste ohne Truhe innerhalb von ±40 s um mindestens 15 W in die passende Richtung geändert hat. Die Regel nutzt nur die Messung, nicht das Modell. Aussortiert: 28.12. 14:26:17 kettle_off und 30.12. 15:05:42 tv_off (E39). Doppelklicks (gleicher Knopf < 5 s) zählen einmal.
- **Zwischenstand (27.12. 12:14 bis 30.12. 23:29):** 421 echte Schaltvorgänge, 438 Meldungen, Schwelle 0 (so lief der Test).

| wirklich / gemeldet | Hochlast | Dauerlast | Motorlast | verpasst | richtig |
|---|---|---|---|---|---|
| Hochlast (Wasserkocher) | 9 | 0 | 0 | 1 | 90 % |
| Dauerlast (Fernseher) | 0 | 10 | 14 | 3 | **37 %** |
| Motorlast (Truhe) | 0 | 4 | 379 | 1 | 99 % |

- **N7b (≥ 70 %): 94,5 % aller Schaltvorgänge richtig.** Diese Zahl wird von der Truhe bestimmt (384 von 421 Vorgängen). Deshalb immer zusammen mit dem Mittel der drei Lasttypen berichten: **75,2 %**. Die Dauerlast allein verfehlt 70 % deutlich.
- Einzelne Schaltvorgänge 96,2 % (397), überlappende (anderer Vorgang innerhalb 60 s) 66,7 % (24).
- **Fehlmeldungen: 22 = 6,3 pro Tag.** Bei keiner änderte sich die Leistung der Truhe (< 5 W) → alle kommen vom Fernseher (Standby, Helligkeit, kurze Einbrüche).
- **Meldezeit:** Median 16 s, höchstens 26 s (N1 ≤ 30 s).
- **Mit t = 0,55 (E40):** 93,1 % insgesamt, Mittel 70,1 %. Die Schwelle hilft hier nicht: 4 richtige Fernseher-Meldungen werden zu „unbekannt“, aber keine der 14 falschen. t bleibt trotzdem 0,55, weil die Regel auf der Validierung festgelegt wurde.
- **Aufgabe 2 mit denselben Daten auf dem PC abgespielt** (C++-Code der Firmware, INT8 Seed 2, E45): 4.995 Minuten, **0 Hinweise**, höchster Score 0,70. Die Laufzeitgrenze (65 min) hätte 5 falsche Hinweise gegeben, weil der Fernseher (≈ 46 W) die Leiste lange über 30 W hält. In der Zeit ist keine Anomalie bekannt; das zeigt also nur wenige Fehlalarme, nicht das Finden von Anomalien.
- **Endgültige Zahlen** nach Ende des Praxistests (≈ 1.–3.1.2027) mit demselben Skript.

---

## Offene Fragen
- **Nach Aufgabe 2:** Ergebnis mit Prof. Rodner besprechen (E34).
- **Mindestdauer für An- und Aus-Phasen** (Flackern, E16/E19).
- **E21 Variante A** (Klasse „andere"): entschieden am 21.12.2026 – wird umgesetzt (Lynx' Entscheidung); falls die Zeit bis 31.12. nicht reicht, Rest im Januar parallel zum Schreiben.
- **Anlaufspitze des Kompressors** (E23): in der Evaluation prüfen, ob Motorlast-EIN als Hochlast erkannt wird.
- Aufteilung Training/Validierung/Test: nach Häusern; jede Aufteilung braucht alle Lasttypen (Häuser 1 und 16 ohne Hochlast).
- Quelle und Format der annotierten REFIT-Anomalien (Rashid et al. 2019).
- Profilfenster: 30 oder 60 min, Schrittweite.
- Zeitraum des Leistungsgraphen auf der Webseite (F6).
