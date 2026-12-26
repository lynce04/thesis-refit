# Notizen für die Bachelorarbeit

Sammlung von Punkten, die später in die Arbeit gehören: Befunde, Begründungen, Zahlen, Abbildungen und Formulierungsideen.
Die Entscheidungen selbst stehen in `decisions.md` (E-Nummern). Hier steht, **was davon in die Arbeit gehört, warum, und in welches Kapitel**.

Hinweis zur Nutzung:
- Die Formulierungsvorschläge sind Entwürfe. Vor der Übernahme in die Arbeit selbst umformulieren und kennzeichnen (KI-Eigenständigkeitserklärung).
- Kein „Geschwaffel": Jede Aussage braucht eine Zahl, eine Abbildung oder eine Quelle.
- Bei jedem Punkt steht die Quelle (Skript, Datei), damit die Zahl später nachprüfbar ist.

---

## 1. Kapitel-Zuordnung (grob, Gliederung noch mit Prof. Rodner abstimmen)

| Kapitel | Inhalte aus diesen Notizen |
|---|---|
| Einführung | Motivation, „Eigene Leistungen und Beiträge" (Abschnitt 6) |
| Grundlagen | REFIT-Datensatz, Lasttypen, Eventerkennung im Gesamtsignal |
| Anforderungsanalyse | F1–F8, N1–N10, R1–R4 (docs/anforderungen.md); N1 → höchstens 2 Punkte nach dem Sprung |
| Technologieauswahl | Framework, TFLite Micro, Hardware (Shelly, ESP32), Übertragung zur Webseite (E13), Wahl der Testgeräte (Abschnitt 8) |
| Architektur | Gesamtsystem ESP32 → Modell → Webseite; gleiche Fensterbildung und gleicher Mindestsprung in Training und Betrieb (Punkte 2.3, 2.8) |
| Implementierung | Datenaufbereitung (Raster, Labels, Ankerung, Bereinigung, Mindestsprung), Training, Portierung |
| Evaluation | Modellvergleich, Laufzeiten (Median, erster Lauf ausgeschlossen), Testhardware und Messaufbau (Abschnitt 8), Praxistest |
| Diskussion / Grenzen | Punkte aus Abschnitt 4 |

---

## 2. Datenaufbereitung (Kapitel Implementierung)

### 2.1 Zwei Zähler, zwei Uhren: Zeitversatz zwischen Gerätekanal und Gesamtsignal (E3, E18)
- **Was:** In REFIT messen Gerätezähler und Hauszähler unabhängig voneinander (nicht synchron, alle 6–8 s). Ein Schaltvorgang erscheint deshalb oft an verschiedenen Rasterpunkten.
- **Zahlen:** Nur bei 26–55 % der Events (je nach Klasse) liegt der Sprung im Gesamtsignal am selben Rasterpunkt wie das Event im Gerätekanal. Bei Hochlast liegt er bei 39 % ein bis zwei Punkte (8–16 s) später.
- **Quelle:** src/exploration/inspect_event_offset.py, reports/event_offset.txt, Tabelle in E18.
- **Warum wichtig:** Das ist der Grund für die Ankerung. Ohne diese Messung wäre die Wahl der Toleranz (±2) nicht begründet.
- **Abbildungsidee:** Balkendiagramm „Anteil der Events je Versatz (−3 … +3, kein Sprung)" pro Klasse.

### 2.2 Methodisches Detail: Gleichstände bei der Suche nach dem größten Sprung
- **Was:** Viele Sprungwerte ΔP sind genau 0, weil REFIT nur bei Änderung speichert und kurze Lücken aufgefüllt werden. `argmax` gibt bei Gleichstand die erste Position zurück. Ohne Prüfung würde ein Fenster ohne jeden Anstieg als Versatz −3 gezählt.
- **Lösung:** Nur einen Sprung in passender Richtung akzeptieren, sonst „kein Sprung". Im endgültigen Verfahren muss der Sprung zusätzlich mindestens 15 W groß sein (2.8).
- **Warum wichtig:** Zeigt sorgfältiges Arbeiten. Ein kurzer Satz in der Implementierung reicht.

### 2.3 Training und Betrieb benutzen dieselbe Fensterbildung (E18)
- **Was:** Auf dem ESP32 gibt es keinen Gerätekanal. Der ESP32 sieht nur das Gesamtsignal und muss das Fenster am Sprung ausrichten. Deshalb werden auch die Trainingsfenster am Sprung im Gesamtsignal ausgerichtet, nicht am Event im Gerätekanal.
- **Rolle der Kanäle:** Gerätekanal = **was** ist passiert (Label) und **ungefähr wann** (Suchbereich). Gesamtsignal = **genau wo** (Fensterposition).
- **Warum wichtig:** Starkes Argument für die Architektur. Wenn Training und Betrieb unterschiedlich aufbereitet werden, kann das Modell im Betrieb schlechter sein als in der Evaluation.
- **Formulierungsvorschlag:** „Der Gerätekanal liefert ausschließlich das Label und einen Suchbereich von ±16 s. Die Fensterposition wird – wie später auf dem Mikrocontroller – am größten Sprung im Gesamtsignal bestimmt. Dadurch werden Trainings- und Betriebsdaten auf dieselbe Weise gebildet."

### 2.4 Vorher/Nachher-Vergleich der Klassenprofile (E17, E18, E20)
- **Was:** Median der Fenster pro Klasse in drei Stufen: ohne Ankerung, mit Ankerung, mit Ankerung und Mindestsprung 15 W.

| Klasse | ohne Ankerung (E17) | mit Ankerung (E18) | + Mindestsprung 15 W (E20) |
|---|---|---|---|
| high_load_on | +320 W | +1.751 W | +1.827 W |
| motor_load_on | +57 W | +96 W | +100 W |
| continuous_load_on | +2 W | +29 W | +68 W |

  (Median bei 0 s. Aus-Klassen gespiegelt, Zahlen in decisions.md.)
- **Abbildungen:** reports/figures/class_profiles_unanchored.png (Datensatz-Version 1, im Git-Verlauf reproduzierbar) und class_profiles_anchored.png (endgültig, mit 15 W).
- **Achtung (Befund 21.12.2026):** Die aktuelle Datei class_profiles_unanchored.png zeigt **nicht** die Stufe ohne Ankerung, sondern die Stufe **mit Ankerung, ohne Mindestsprung 15 W und vor dem Entfernen der Kopien** (Hochlast EIN +1.751 W, Dauerlast EIN +30 W, n = 76.299; nur die Achsenbeschriftung sagt noch „event“). Die echte Abbildung ohne Ankerung (+320 W) muss aus dem Datensatz von E17 (Git-Verlauf) neu erzeugt werden. Bis dahin Datei umbenennen in class_profiles_anchored_no_minjump.png. Darstellung in beiden Dateien: Linie = Median, Band = 25.–75. Perzentil, y = Leistung minus Mittel der 6 Punkte vor dem Sprung. Am besten nebeneinander oder als 2-Zeilen-Abbildung (nur EIN-Klassen, um Platz zu sparen).
- **Nebenbefund:** Die Bereinigung der gemeinsamen Anker (2.6) ändert die Profile kaum (1.756 → 1.751 W). Sie entfernt also nur Kopien und unklare Fälle.
- **Warum wichtig:** Zeigt mit einer Abbildung, dass Ankerung und Mindestsprung funktionieren. Gut für die Arbeit, weil quantitativ und sofort verständlich.

### 2.5 Wahl der Toleranz ±2 (E18)
- **Zahlen:** ±2 erfasst 80–92 % der Events jeder Klasse (Messung mit ±3). ±3 bringt nur 7–17 Prozentpunkte mehr, und dort sind die Sprünge kleiner oder auf Rauschniveau (Dauerlast EIN bei −3: Median 9 W).
- **Verworfene Alternative:** asymmetrisch −1 … +2. Verliert 30 % von Motorlast AUS.
- **Kernsatz:** Falsche Labels sind schlimmer als verlorene Beispiele.

### 2.6 Gemeinsame Anker und Dubletten (E19)
- **Was:** 18.271 Anker (4 % der Fenster) wurden von mehr als einem Event beansprucht.
- **Drei Ursachen:** Flackern im selben Kanal (vor allem Dauerlast, 77–87 % gleicher Kanal), zwei Geräte desselben Typs gleichzeitig (vor allem Motorlast, 69–74 % verschiedene Kanäle), zwei Geräte verschiedener Typen gleichzeitig (mehrdeutig).
- **Regel:** Gleiche Labels → eine Kopie behalten. Unterschiedliche Labels → alle verwerfen.
- **Zahlen (endgültig, mit 15 W):** 11.397 Kopien und 10.622 mehrdeutige Fenster entfernt.
- **Warum Kopien stören:** Gleiche Fenster zählen im Training doppelt (mehr Gewicht) und in der Evaluation doppelt (verfälschte Metriken).
- **Warum kein Verlust:** Das zweite Event hatte nie ein eigenes Fenster; beide zeigten auf denselben Sprung.
- **Warum wichtig:** Überlappende Events sind ein bekanntes Problem der Eventerkennung im Gesamtsignal. Hier ist es quantifiziert und mit einer einfachen Regel behandelt.

### 2.7 Aus früheren Entscheidungen (kurz, Details in decisions.md)
- **Raster 8 s** (E7): Zielkonflikt zwischen verlorenen Sprüngen und aufgefüllten Werten, Tabelle mit 6/8/10/15 s.
- **Letzter Wert statt Mittelwert** (E5): Mittelwert verschmiert den Sprung.
- **Event = Zustandswechsel an einer Schwelle** (E16): Einzelsprung-Schwelle erzeugte unpassende ON/OFF-Zahlen (Wasserkocher 8.335 ON vs. 12.303 OFF). Mit Zustandswechsel passen sie (3.529 vs. 3.527).
- **Schwellen aus Histogrammen** (E16): Schwelle liegt in der Lücke zwischen „aus" und „Betrieb". Robust: 200 → 500 W ändert die Eventzahlen nur um 0,3–4,8 %.
- **Ausschluss flackernder Kanäle** (E15): Dauerlast-Events 429.829 → 46.075; ca. 89 % waren Schein-Events.
- **Lasttypen statt Geräte** (E2): Testgeräte gibt es in REFIT kaum als eigene Kanäle.
- **Häuser 1 und 16 ohne Hochlast** (E15): wichtig für die Aufteilung nach Häusern.

### 2.8 Mindestsprung 15 W am Anker (E20)
- **Problem:** Die Leistung im Haus schwankt ständig um einige Watt. Ohne Mindestwert findet die Suche fast immer irgendeinen kleinen Sprung und setzt das Fenster auf Rauschen. Das Fenster zeigt dann keinen Gerätesprung, trägt aber ein Gerätelabel → falsches Label.
- **Beleg:** Ohne Mindestwert lagen bei Dauerlast 25 % der Anker bei 6–7 W oder darunter, bei Motorlast AUS 10 % bei 3 W oder darunter.
- **Warum ein Wert für alle Klassen:** Der ESP32 sucht zuerst den Sprung und fragt danach das Modell. Beim Sprung ist der Lasttyp noch unbekannt, also kann die Schwelle nicht vom Lasttyp abhängen. Das Training nutzt dieselbe Regel.
- **Warum 15 W:** gleich der kleinsten Einschaltschwelle (E16, Dauerlast); entfernt den Großteil der Rauschanker; Dauerlast behält ca. 25.000 Fenster pro Richtung.
- **Tabelle:** behaltene Fenster je Mindestsprung 5/10/15/20/30 W (E20) – gut als Tabelle in der Arbeit, zeigt den Zielkonflikt.
- **Wirkung:** 25-%-Wert der Sprunghöhe bei Dauerlast von 6–7 W auf 32–37 W, bei Motorlast AUS von 23 W auf 44 W; Median bei 0 s im Klassenprofil Dauerlast EIN von +29 W auf +68 W; Anteil der Anker bei Versatz 0 steigt.
- **Bestätigt mit eigenen Geräten:** alle gewählten Testgeräte springen um mindestens das Dreifache (Abschnitt 8.3).
- **Formulierungsvorschlag:** „Ein Sprung wird nur dann als möglicher Schaltvorgang gewertet, wenn er mindestens 15 W beträgt. Dieser Wert entspricht der kleinsten verwendeten Einschaltschwelle und gilt einheitlich für alle Klassen, da der Lasttyp zum Zeitpunkt der Sprungerkennung auf dem Mikrocontroller noch nicht bekannt ist."

### 2.9 Datenfluss: von den Events zum Datensatz (E20)
- **Warum wichtig:** Zeigt dem Leser genau, wo jedes Event geblieben ist. Beantwortet auch die Frage, warum event_counts.csv mehr Events enthält als der Datensatz Fenster (verschiedene Fragen: Schaltvorgänge vs. nutzbare Trainingsbeispiele).

| Schritt | Anzahl |
|---|---|
| Events in den Gerätekanälen | 994.416 |
| − kein Anker (kein Sprung ≥ 15 W in ±2) | −169.133 |
| − ungültiges Fenster (Rand, Lücke) | −212 |
| = Fenster mit Anker | 825.071 |
| − Kopien (gleicher Anker, gleiches Label) | −11.397 |
| − mehrdeutig (gleicher Anker, verschiedene Labels) | −10.622 |
| = **Datensatz** | **803.052 (80,8 %)** |

- **Pro Klasse behalten:** Hochlast 88–90 %, Motorlast EIN 90 %, Motorlast AUS 75 %, Dauerlast 53–57 %.
- **Klassenanteile im Datensatz:** Motorlast 76,2 %, Hochlast 17,5 %, Dauerlast 6,3 %.

---

## 3. Befunde, die einen Satz in der Arbeit wert sind

### 3.1 Genauigkeit des Eventzeitpunkts (E16)
- Der Eventzeitpunkt ist das Überschreiten der Einschaltschwelle, nicht der größte Sprung. Bei mehrstufigem Ausschalten kann er 1–2 Rasterpunkte nach dem größten Abfall liegen.
- **Beleg:** Motorlast AUS ist nach links verschoben (−2: 15 %, Median −59 W).
- **Beispiel:** Kühlschrank 85 W → 35 W (großer Abfall, aber noch über 30 W) → 5 W (Schwelle unterschritten, Event).
- **Formulierungsvorschlag:** „Der Eventzeitpunkt ist als Überschreiten der Einschaltschwelle definiert und kann bei mehrstufigem Ausschalten 1–2 Rasterpunkte nach dem größten Leistungsabfall liegen. Die genaue Position des Fensters wird deshalb nicht aus dem Gerätekanal, sondern aus dem Sprung im Gesamtsignal bestimmt."

### 3.2 Negativer Versatz ist plausibel
- Versatz −1 heißt: Der Hauszähler zeigt den Sprung 8 s **bevor** der Gerätekanal das Event meldet.
- Drei Ursachen: Auch der Gerätezähler meldet manchmal später; mehrstufiges Ausschalten (3.1); manchmal schaltet ein anderes Gerät gleichzeitig.
- Bei EIN-Events seltener (−1: 8–10 %) als positive Versätze → der Hauszähler ist häufiger der spätere.

### 3.3 Abfall nach dem Sprung im Klassenprofil: Physik und Auswahleffekt
- Nach dem Sprung fällt der Median leicht (z. B. Hochlast EIN 1.827 → 1.674 W).
- **Physik:** Anlaufstrom von Kompressoren; taktende oder kurz laufende Geräte. **Am eigenen Gefriergerät gemessen:** ca. 69 W nach dem Start, fällt während des Laufs auf ca. 51 W (E23). Erklärt auch, warum Motorlast-AUS-Sprünge kleiner sind als EIN-Sprünge (REFIT: 77 vs. 102 W; eigenes Gerät: 51 vs. 70 W).
- **Methode:** Auswahleffekt (Regression zur Mitte). Weil der größte Sprung gewählt wird, wird bevorzugt ein Punkt gewählt, an dem zufälliges Rauschen den Sprung größer macht. Der nächste Punkt fällt zurück.
- **Beleg für den Auswahleffekt:** Bei Dauerlast fiel der Median nach dem Sprung ohne Mindestsprung um ca. 30 % (29 → 20 W). Nach Entfernen der Rauschanker (15 W) nur noch um ca. 10 % (68 → 61 W). Der größte Teil des Abfalls war also der Auswahleffekt bei kleinen, verrauschten Sprüngen, nicht Physik.
- **Warum wichtig:** Zeigt, dass man das eigene Verfahren kritisch prüft und die Erklärung mit Daten bestätigt (REFIT und eigene Messung). Zwei bis drei Sätze.

### 3.4 Dauerlast ist die schwierigste Klasse
- Typischer Sprung im Gesamtsignal klein (Median vor dem Mindestsprung 24–33 W, danach ca. 70 W); fast die Hälfte der Events bleibt ohne Sprung ≥ 15 W.
- Kleinste Klasse im Datensatz (6,3 %).
- Sprunghöhe überschneidet sich mit Motorlast (REFIT-Median 70 vs. 102 W; eigene Geräte: Fernseher 45 W, Gefriergerät 70 W) → Verwechslung Dauerlast ↔ Motorlast als häufigster Fehler zu erwarten.
- Erwartung für die Evaluation: niedrigste Erkennungsrate bei Dauerlast. Das vorher zu sagen und dann zu bestätigen, ist stärker als es nachträglich zu erklären.
- Zusammenhang mit dem Praxistest: Der ursprünglich geplante Monitor wäre mit 11–15 W gar nicht erkennbar (8.3).

### 3.5 Events ohne sichtbaren Sprung
- Schon ohne Mindestsprung hatten 2,4–4,4 % der Events innerhalb der Toleranz keinen Sprung in passender Richtung, auch 2,4 % der Hochlast-Events (> 500 W).
- Vermutung: Ausfälle des Hauszählers von 24–120 s, die flach aufgefüllt wurden (E6).
- Als Einschränkung erwähnen, nicht untersucht.

### 3.6 Unplausibel große Sprünge bei Dauerlast (E20)
- Bei Dauerlast liegt der Mittelwert der Sprunghöhe bei 420–470 W, das Maximum bei ca. 16 kW, der Median aber nur bei ca. 70 W.
- Deutung: Gleichzeitig schaltet ein großes Gerät **ohne eigenen Kanal** in REFIT (z. B. Waschmaschine). Das Fenster zeigt dessen Sprung, das Label sagt Dauerlast.
- Anteil noch nicht gezählt. Zeigt eine Grenze des Verfahrens: Nicht alle Geräte im Haus sind gemessen.

### 3.7 Messfehler im Gesamtsignal
- Sprünge bis 65.622 W kommen vor, physikalisch unmöglich (Hausanschluss ca. 23 kW).
- Selten; bei der Normalisierung im Training berücksichtigen (z. B. Begrenzen). Ein Satz in der Implementierung.

### 3.8 Selbst gefundene Fehler und Korrekturen
- Erste Umsetzung des Mindestsprungs prüfte mit `<=` statt `<` (Sprünge von genau 15 W fielen weg, 799.691 statt 803.052 Fenster). Behoben.
- Ausgaben über PowerShell `>` wurden als UTF-16 gespeichert (requirements.txt, reports/event_offset.txt); auf UTF-8 umgestellt (wichtig für Reproduzierbarkeit, N10).
- Das erste Mess-Skript für die Shelly brach bei einer einzigen ausbleibenden Antwort ab; danach mit Fehlerbehandlung und sofortigem Speichern jedes Messwerts.
- Für die Arbeit selbst nicht nötig; zeigt aber, warum Prüfungen der Ergebnisse (min, max, Summen im Datenfluss) zur Pipeline gehören. Eventuell ein Satz zur Qualitätssicherung.

### 3.9 Vorgänge kürzer als ein Rasterabstand (E7, E23)
- Mit `resample().last()` bleibt pro 8-s-Fach nur der letzte Wert. Vorgänge, die kürzer als 8 s sind, können ganz verschwinden.
- **Belege aus eigenen Messungen:** ein Fernseher, der nach ca. 7 s wieder ausgeschaltet wurde; die Anlaufspitze des Gefriergeräts (ca. 772 W für 2 s).
- **Folge:** Sehr kurze Schaltvorgänge kann das System grundsätzlich nicht erkennen; kurze Spitzen werden nur zufällig erfasst (siehe 8.5).

---

## 4. Grenzen und Einschränkungen (Kapitel Diskussion)
- Zeitversatz der REFIT-Sensoren: Ankerung kann den falschen Sprung wählen, wenn ein anderes Gerät in ±16 s schaltet.
- Überlappende Events mit **verschiedenen** Ankern werden nicht erkannt (E19).
- Geräte ohne eigenen Kanal können Fenster mit falschem Label erzeugen (3.6) und sind im Betrieb mögliche Fehlalarme (E21).
- Flackern um die Schwelle ohne Mindestdauer (E16) – falls bis zur Abgabe nicht umgesetzt.
- Dauerlast verliert durch den Mindestsprung fast die Hälfte ihrer Events; Geräte mit Sprüngen unter 15 W (z. B. ein Monitor mit 11 W) werden grundsätzlich nicht erkannt.
- Vorgänge kürzer als 8 s werden nicht oder nur zufällig erfasst (3.9).
- Anlaufspitzen von Kompressoren können Motorlast wie Hochlast aussehen lassen (8.5).
- Gerätewechsel laut ReadMe nicht berücksichtigt (Haus 7 Kanal 3, Haus 10 Kanal 2).
- Haus 16 Fernseher: Schwelle grenzwertig.
- Lasttyp statt Gerät: Zwei Geräte desselben Typs an einer Messsteckdose sind nicht unterscheidbar (E2).
- Training nur auf REFIT (britische Haushalte, 2013–2015); Übertragbarkeit auf eigene Messung mit Shelly wird im Praxistest geprüft.
- WLAN-Abfragen der Shelly fallen gelegentlich aus (einzelne Abfragen, einmal ca. 3 min); im Praxistest zu protokollieren.

---

## 5. Abbildungen und Tabellen (Kandidaten)

| Nr. | Inhalt | Datei / Quelle | Kapitel |
|---|---|---|---|
| A1 | Wasserkocher-Vorgang mit Schwankungen und zweistufigem Ausschalten | reports/figures/event_house2_channel8.png | Implementierung (E16) |
| A2 | Histogramme mit gewählter Schwelle | reports/figures/histogram_house2.png | Implementierung (E16) |
| A3 | Versatz je Klasse (Balken) | neu erstellen aus reports/event_offset.txt | Implementierung (E18) |
| A4 | Klassenprofile vorher/nachher | class_profiles_unanchored.png, class_profiles_anchored.png | Implementierung (E18, E20) |
| A5 | Leistungsverläufe der Testgeräte (Wasserkocher, Fernseher, Gefriergerät mit Anlaufspitze) | neu erstellen aus data/raw/kettle.csv, tv.csv, freezer.csv | Technologieauswahl / Evaluation (E23) |
| T1 | Rastervergleich 6/8/10/15 s | E7 | Implementierung |
| T2 | Lasttypen, Kanäle, Eventzahlen | E15/E16 | Implementierung |
| T3 | Versatz und Sprunghöhe je Klasse | E18 | Implementierung |
| T4 | Gemeinsame Anker nach Label-Kombination | E19 | Implementierung |
| T5 | Behaltene Fenster je Mindestsprung | E20 | Implementierung |
| T6 | Datenfluss Events → Datensatz | E20 / Abschnitt 2.9 | Implementierung |
| T7 | Testhardware (Shelly, Firmware, ESP32) und Konfiguration | E8, E11 | Evaluation |
| T8 | Leistung der Testgeräte (an, aus, Sprung) und Vergleich mit REFIT | E23 | Technologieauswahl / Evaluation |

---

## 6. Kandidaten für „Eigene Leistungen und Beiträge" (3–5 Punkte, mit Prof. Rodner abstimmen)
Entwurf, wird mit dem Projekt weiterentwickelt. Jeder Punkt braucht später einen Verweis auf einen Abschnitt.
1. Aufbereitung von REFIT zu einem Datensatz für die Eventerkennung nach Lasttyp: Labels aus Gerätekanälen per Zustandswechsel, Ausrichtung der Fenster am Sprung im Gesamtsignal mit derselben Regel wie im späteren Betrieb, Bereinigung überlappender Events. (→ Implementierung, Datenaufbereitung)
2. Vergleich von LSTM, TCN und Tiny Transformer für Eventerkennung und Profil-Anomalieerkennung unter den Speicher- und Laufzeitgrenzen des ESP32-S3. (→ Evaluation)
3. Umsetzung auf dem ESP32-S3 mit lokaler Messsteckdose und Webseite, ohne Cloud. (→ Implementierung, Architektur)
4. Praxistest mit eigenen Messungen zur Prüfung der Übertragbarkeit von REFIT auf ein reales Messsystem, mit messbasierter Auswahl der Testgeräte. (→ Evaluation)

---

## 7. Merkliste für spätere Dokumente
- **Treffen mit Prof. Rodner (Woche ab 14.12.2026):** Gliederung besprechen. Testgeräte (Wasserkocher, Fernseher, Gefriergerät) wurden von Lynx selbst festgelegt und gelten als entschieden; im Treffen nur kurz mit den Messwerten aus E23 erwähnen.
- **E21:** entschieden (Sicherheitsschwelle B; Klasse „andere" A optional, Entscheidung bis 20.12.).
- **Repo-Struktur:** am 14.12. aufgeräumt (E9); README mit Pipeline-Befehlen. Für die Arbeit (Kapitel Implementierung / Anhang): Ordnerstruktur kurz zeigen, Verweis auf Repository (Vorgabe Prof. Rodner).
- **Technologieauswahl:** ML-Framework entschieden (E25, Abschnitt 9). Noch offen: Übertragung zur Webseite (E13), Begründung der Hardware gegenüber Alternativen.
- **Evaluationsprotokoll:** geschrieben (docs/evaluationsprotokoll.md, v2 vom 13.12.); Abschnitt 6 (Aufgabe 2) noch zu ergänzen.
- **Gliederung:** Entwurf v1 in docs/gliederung.md; im Treffen mit Prof. Rodner abstimmen.
- **Zeitplan:** docs/zeitplan.md (Projektende 31.12.2026, Abgabe 01.02.2027).
- **docs/ai_usage.md:** beginnen (KI-Nutzung dokumentieren).

---

## 8. Testhardware und Messaufbau (Kapitel Technologieauswahl / Evaluation)

### 8.1 Shelly Plug M Gen3: Konfiguration (E8)
- Modell `S3PL-30110EU`, Firmware `2.1.99-plugmg3prod1`, während aller Messungen unverändert.
- Cloud, eigener WLAN-Zugangspunkt, Bluetooth-Steuerung, MQTT, Matter aus → keine Messdaten verlassen das lokale Netz (N8a). Nur die Uhrzeit kommt aus dem Internet (`time.cloudflare.com`).
- Einschaltverhalten nach Stromausfall „letzten Zustand wiederherstellen".
- Feste IP-Adresse über den Router.
- **Warum wichtig:** Die Vorgabe des Betreuers verlangt die Angabe der Testhardware; N8a (Datenschutz) wird damit konkret belegt.
- **Formulierungsvorschlag:** „Die Messsteckdose wurde ausschließlich lokal betrieben: Cloud-Anbindung, eigener Zugangspunkt, Bluetooth-Steuerung, MQTT und Matter waren deaktiviert. Die Leistungswerte wurden über die lokale HTTP-Schnittstelle (`Switch.GetStatus`) abgefragt."

### 8.2 Aktualisierungsrate und Zuverlässigkeit der Shelly (E8)
- Messung: 1 Abfrage pro Sekunde, fünf Läufe (300 s bis 1 h).
- Ergebnis: Der Messwert ändert sich teils im Sekundenabstand → mindestens 1 Messwert pro Sekunde; für das 8-s-Raster ausreichend. Längere Abstände nur bei konstanter Last (Auflösung 0,1 W).
- Ausfälle: einzelne Abfragen ohne Antwort (0–2 von ca. 300), einmal ca. 3 min ohne Antwort bei 1 h Messung; die Shelly selbst lief ohne Neustart → Ursache im WLAN. Abfrage-Code braucht Fehlerbehandlung; Ausfälle im Praxistest protokollieren.
- **Warum wichtig:** Begründet, dass die Abtastung der Shelly das 8-s-Raster nicht begrenzt; zeigt außerdem eine reale Störgröße (WLAN-Ausfälle) für den Praxistest.

### 8.3 Wahl der Testgeräte anhand von Messungen (E14, E22, E23)

| Gerät | Lasttyp | Sprung EIN / AUS | REFIT-Median (EIN) | Bewertung |
|---|---|---|---|---|
| Wasserkocher | Hochlast | ca. +2.085 / −2.078 W | 1.901 W | passt sehr gut |
| Fernseher | Dauerlast | ca. +45 / −46 W | 70 W | 3 × Mindestsprung, im unteren REFIT-Bereich |
| Monitor (verworfen) | Dauerlast | ca. +11–15 W | 70 W | unter bzw. an der Mindestsprunghöhe |
| Gefriergerät | Motorlast | ca. +70 / −51 W | 102 W (AUS 77 W) | gleiche Größenordnung |

- **Testgeräte (für die Angabe der Testhardware):**
  - Fernseher: LG 43LX310C (Modell 43LX310C-ZA), gebaut 06/2016, Typenschild 60 W; gemessen 45–47 W.
  - Gefriergerät: Bomann-Gefriertruhe, kein lesbares Typenschild → Leistung nur gemessen.
  - Wasserkocher: Tristar PD-9056W (1,7 L, Strix-Regler), Nennleistung 2.200 W; gemessen ca. 2.085 W (ca. 5 % unter Nennwert, typisch bei Netzspannung unter 230 V bzw. Nennwert als Obergrenze).
- **Kernaussage für die Arbeit:** Die Testgeräte wurden nicht nur nach Verfügbarkeit gewählt, sondern anhand von zwei Kriterien geprüft: (1) Ist der Sprung größer als der Mindestsprung des Systems? (2) Kommt der Lasttyp in den Trainingsdaten in ähnlicher Größe vor?
- **Formulierungsvorschlag:** „Der ursprünglich vorgesehene Monitor zog im Betrieb nur 11–15 W und lag damit an der Mindestsprunghöhe von 15 W. Er wurde deshalb durch einen Fernseher (ca. 45 W) ersetzt, der zudem der häufigsten Dauerlast-Quelle in REFIT entspricht. Analog ersetzt ein Gefriergerät (ca. 70 W) den Ventilator als Motorlast."

### 8.4 Praktische Regeln für den Praxistest (aus den Messungen)
- Fremde Geräte (z. B. Fire-TV-Stick) an eine separate Steckdose.
- HDMI-CEC ausschalten oder nur mit der Fernbedienung schalten.
- „Quick Start"/„Instant On" am Fernseher aus; Bild und Helligkeit konstant.
- Jeder Schaltvorgang von Wasserkocher und Fernseher wird mit Uhrzeit protokolliert (Grundwahrheit für N7b); Gefriergerät über zweite Shelly automatisch. Deckelöffnungen des Gefriergeräts ebenfalls notieren (verändern den Kompressortakt; bei der eigenen Messung war ein zweiter, nur 5,5 min langer Lauf nicht sicher erklärbar).
- Laptop bzw. ESP32 dürfen während der Messung nicht in den Ruhezustand gehen; Messwerte sofort speichern.

### 8.5 Anlaufspitze des Kompressors (E23)
- Beim Einschalten zieht das Gefriergerät für ca. 2 s ca. 772 W, danach ca. 70 W.
- Fragt das System im 8-s-Raster zufällig in diesen 2 s ab (ca. 1 von 4 Fällen), sieht es einen Sprung von ca. 770 W → ähnlich einer Hochlast → mögliche Fehlklassifikation Motorlast → Hochlast.
- REFIT tastet ebenfalls im 6–8-s-Takt ab; dieselben Fälle kommen dort vermutlich vor (Hinweis: Maxima der Motorlast-Sprünge im Datensatz bis über 20 kW sind aber Messfehler, nicht Anlaufspitzen).
- **Warum wichtig:** Konkrete, physikalisch begründete Fehlerquelle; in der Evaluation (Verwechslungsmatrix, Praxistest) gezielt prüfen. Gutes Beispiel dafür, wie die Abtastrate die Erkennbarkeit beeinflusst.

### 8.6 Ähnliche Sprunghöhe von Dauerlast und Motorlast (E23)
- Fernseher ca. 45 W, Gefriergerät ca. 70 W; in REFIT Dauerlast-Median 70 W, Motorlast-Median 102 W → Überschneidung.
- Mit 2 Punkten nach dem Sprung (16 s, E12) sieht das Modell vom langsamen Leistungsabfall des Kompressors (69 → 51 W über Minuten) nur den Anfang.
- **Erwartung:** Verwechslung Dauerlast ↔ Motorlast als häufigster Fehler. Das E12-Experiment (n = 1–4 Punkte nach dem Sprung) zeigt, ob mehr Punkte hier helfen.

---

## 9. Technologieauswahl: ML-Framework (E25)
- **Wahl:** TensorFlow/Keras → INT8-TFLite → TFLite Micro (`esp-tflite-micro`) auf ESP-IDF.
- **Kriterien aus den Anforderungen:** läuft lokal auf dem ESP32-S3 (R2, N8a), INT8 für Größe und Laufzeit (N3b, N2, N5), reproduzierbar aus dem Repo (N10), alle drei Modelltypen darstellbar (Modellvergleich).
- **Alternativen und Grund der Ablehnung:** PyTorch + ExecuTorch (ESP-Backend noch Prototyp), Edge Impulse (Plattform, wenig Kontrolle, Reproduzierbarkeit), emlearn (keine neuronalen Netze).
- **Ehrlich erwähnen:** TensorFlow seit 2.22 im Wartungsmodus; ExecuTorch wäre langfristig die modernere Wahl (→ Ausblick).
- **Warum wichtig:** Genau diese Art Begründung (Alternativen gegen Anforderungen) verlangt Prof. Rodner im Kapitel Technologieauswahl. Tabelle Option × Kriterium bietet sich an.
- **Smoke-Test (E25):** alle drei Modelltypen lassen sich rein in INT8 umwandeln und laufen im TFLite-Micro-Interpreter – aber nur mit fester Batchgröße 1, und das LSTM nur ausgerollt (`unroll=True`). Gut für die Arbeit: zeigt, dass die Technologiewahl vor dem Training praktisch geprüft wurde, und erklärt eine Implementierungsentscheidung (Tabelle in E25).
- **Implementierungsdetail für später:** Training mit variabler Batchgröße; für die Umwandlung dieselbe Architektur mit `batch_size=1` bauen und die Gewichte übertragen (`set_weights`).

---

## 10. Baseline (E26) – Kapitel Evaluation
- **Ergebnis:** Entscheidungsbaum (Tiefe 3) auf der Sprunghöhe: Macro-F1 0,665 auf der Validierung. Das ist die Messlatte für LSTM, TCN und Transformer (N4).
- **Gut für die Arbeit:** Die gelernten Regeln sind lesbar (Tabelle in E26) und zeigen anschaulich, was „nur die Sprunghöhe" leisten kann. Die Verwechslungsmatrix zeigt genau die erwartete Schwäche (Dauerlast ↔ Motorlast, Precision ca. 0,2).
- **Argumentationslinie:** Erwartung vorher formuliert (E23, Abschnitt 3.4) → Baseline bestätigt sie → Frage an die Modelle: Hilft die Form des Fensters (Punkte davor und danach), Dauerlast und Motorlast zu trennen?
- **Abbildungsidee:** Verwechslungsmatrix der Baseline neben der des besten Modells (gleiche Achsen).
- **Beispiel mit eigenen Geräten:** Fernseher AUS (−46 W) würde von der Baseline als Motorlast erkannt (Grenze −34,5 W), Gefriergerät EIN (+70 W) liegt knapp an der Grenze 67,5 W.

---

## 11. Modellsuche und Endtraining (E29–E31) – Kapitel Evaluation / Methodik
- **Ergebnis:** TCN 0,681 ± 0,004, Transformer 0,681 ± 0,004, LSTM 0,667 ± 0,006 (Validierung, 3 Seeds), Baseline 0,665. Zentrale Aussage: Die Architektur ändert wenig; die Information im 9-Punkte-Fenster begrenzt die Trennung Dauerlast ↔ Motorlast (E30).
- **In der Methodik ehrlich erwähnen:**
  - **Gleiches Budget, unterschiedlicher Anteil des Suchraums:** 20 Versuche decken beim TCN 20 von 36 (56 %), beim Transformer 20 von 27 (74 %) und beim LSTM 20 von 24 (83 %) Kombinationen ab. Gleiches Budget war die Vorgabe (fair nach Rechenaufwand); das LSTM wurde also eher gründlicher durchsucht und liegt trotzdem hinten.
  - **Validierung hat zwei Aufgaben:** EarlyStopping (val_loss) und Auswahl der Variante (Macro-F1). Die Validierungswerte sind deshalb leicht optimistisch → genau dafür gibt es den Test, der nur einmal am Ende benutzt wird (E24).
  - **Reproduzierbarkeit hat Grenzen:** `keras.utils.set_random_seed` legt den Zufall fest, aber TensorFlow rechnet auf der CPU mit mehreren Threads nicht immer bitgenau gleich. Deshalb werden 3 Seeds als Mittelwert ± Std. berichtet (N10) statt eines Einzelwerts.
