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
| Anforderungsanalyse | F1–F8, N1–N10, R1–R4 (anforderungen.md); N1 → höchstens 2 Punkte nach dem Sprung |
| Technologieauswahl | Framework, TFLite Micro, Hardware, Übertragung zur Webseite (E13) |
| Architektur | Gesamtsystem ESP32 → Modell → Webseite; gleiche Fensterbildung in Training und Betrieb (Punkt 2.3) |
| Implementierung | Datenaufbereitung (Raster, Labels, Ankerung, Bereinigung), Training, Portierung |
| Evaluation | Modellvergleich, Laufzeiten (Median, erster Lauf ausgeschlossen), Praxistest |
| Diskussion / Grenzen | Punkte aus Abschnitt 4 |

---

## 2. Datenaufbereitung (Kapitel Implementierung)

### 2.1 Zwei Zähler, zwei Uhren: Zeitversatz zwischen Gerätekanal und Gesamtsignal (E3, E18)
- **Was:** In REFIT messen Gerätezähler und Hauszähler unabhängig voneinander (nicht synchron, alle 6–8 s). Ein Schaltvorgang erscheint deshalb oft an verschiedenen Rasterpunkten.
- **Zahlen:** Nur bei 26–55 % der Events (je nach Klasse) liegt der Sprung im Gesamtsignal am selben Rasterpunkt wie das Event im Gerätekanal. Bei Hochlast liegt er bei 39 % ein bis zwei Punkte (8–16 s) später.
- **Quelle:** src/inspect_event_offset.py, reports/event_offset.txt, Tabelle in E18.
- **Warum wichtig:** Das ist der Grund für die Ankerung. Ohne diese Messung wäre die Wahl der Toleranz (±2) nicht begründet.
- **Abbildungsidee:** Balkendiagramm „Anteil der Events je Versatz (−3 … +3, kein Sprung)" pro Klasse.

### 2.2 Methodisches Detail: Gleichstände bei der Suche nach dem größten Sprung
- **Was:** Viele Sprungwerte ΔP sind genau 0, weil REFIT nur bei Änderung speichert und kurze Lücken aufgefüllt werden. `argmax` gibt bei Gleichstand die erste Position zurück. Ohne Prüfung würde ein Fenster ohne jeden Anstieg als Versatz −3 gezählt.
- **Lösung:** Nur einen Sprung in passender Richtung akzeptieren (> 0 bei EIN, < 0 bei AUS), sonst „kein Sprung".
- **Warum wichtig:** Zeigt sorgfältiges Arbeiten. Ein kurzer Satz in der Implementierung reicht.

### 2.3 Training und Betrieb benutzen dieselbe Fensterbildung (E18)
- **Was:** Auf dem ESP32 gibt es keinen Gerätekanal. Der ESP32 sieht nur das Gesamtsignal und muss das Fenster am Sprung ausrichten. Deshalb werden auch die Trainingsfenster am Sprung im Gesamtsignal ausgerichtet, nicht am Event im Gerätekanal.
- **Rolle der Kanäle:** Gerätekanal = **was** ist passiert (Label) und **ungefähr wann** (Suchbereich). Gesamtsignal = **genau wo** (Fensterposition).
- **Warum wichtig:** Starkes Argument für die Architektur. Wenn Training und Betrieb unterschiedlich aufbereitet werden, kann das Modell im Betrieb schlechter sein als in der Evaluation.
- **Formulierungsvorschlag:** „Der Gerätekanal liefert ausschließlich das Label und einen Suchbereich von ±16 s. Die Fensterposition wird – wie später auf dem Mikrocontroller – am größten Sprung im Gesamtsignal bestimmt. Dadurch werden Trainings- und Betriebsdaten auf dieselbe Weise gebildet."

### 2.4 Vorher/Nachher-Vergleich der Klassenprofile (E17, E18)
- **Was:** Median der Fenster pro Klasse, vor und nach der Ankerung.
- **Zahlen (Median bei 0 s):** Hochlast EIN +320 W → +1.756 W; Motorlast EIN +57 W → +98 W; Dauerlast EIN +2 W → +30 W.
- **Abbildungen:** reports/figures/class_profiles_unanchored.png und class_profiles_anchored.png. Am besten nebeneinander oder als 2-Zeilen-Abbildung (nur EIN-Klassen, um Platz zu sparen).
- **Warum wichtig:** Zeigt mit einer Abbildung, dass die Ankerung funktioniert. Gut für die Arbeit, weil quantitativ und sofort verständlich.

### 2.5 Wahl der Toleranz ±2 (E18)
- **Zahlen:** ±2 erfasst 80–92 % der Events jeder Klasse (Messung mit ±3). ±3 bringt nur 7–17 Prozentpunkte mehr, und dort sind die Sprünge kleiner oder auf Rauschniveau (Dauerlast EIN bei −3: Median 9 W).
- **Verworfene Alternative:** asymmetrisch −1 … +2. Verliert 30 % von Motorlast AUS.
- **Kernsatz:** Falsche Labels sind schlimmer als verlorene Beispiele.

### 2.6 Gemeinsame Anker und Dubletten (E19)
- **Was:** 18.271 Anker (4 % der Fenster) wurden von mehr als einem Event beansprucht.
- **Drei Ursachen:** Flackern im selben Kanal (vor allem Dauerlast), zwei Geräte desselben Typs gleichzeitig (vor allem Motorlast), zwei Geräte verschiedener Typen gleichzeitig (mehrdeutig).
- **Regel:** Gleiche Labels → eine Kopie behalten. Unterschiedliche Labels → alle verwerfen.
- **Warum Kopien stören:** Gleiche Fenster zählen im Training doppelt (mehr Gewicht) und in der Evaluation doppelt (verfälschte Metriken).
- **Warum wichtig:** Überlappende Events sind ein bekanntes Problem der Eventerkennung im Gesamtsignal. Hier ist es quantifiziert und mit einer einfachen Regel behandelt.

### 2.7 Aus früheren Entscheidungen (kurz, Details in decisions.md)
- **Raster 8 s** (E7): Zielkonflikt zwischen verlorenen Sprüngen und aufgefüllten Werten, Tabelle mit 6/8/10/15 s.
- **Letzter Wert statt Mittelwert** (E5): Mittelwert verschmiert den Sprung.
- **Event = Zustandswechsel an einer Schwelle** (E16): Einzelsprung-Schwelle erzeugte unpassende ON/OFF-Zahlen (Wasserkocher 8.335 ON vs. 12.303 OFF). Mit Zustandswechsel passen sie (3.529 vs. 3.527).
- **Schwellen aus Histogrammen** (E16): Schwelle liegt in der Lücke zwischen „aus" und „Betrieb". Robust: 200 → 500 W ändert die Eventzahlen nur um 0,3–4,8 %.
- **Ausschluss flackernder Kanäle** (E15): Dauerlast-Events 429.829 → 46.075; ca. 89 % waren Schein-Events.
- **Lasttypen statt Geräte** (E2): Testgeräte (Monitor, Ventilator) gibt es in REFIT kaum als eigene Kanäle.
- **Klassenungleichgewicht** (E16): Motorlast ca. 75 % der Events → beim Training berücksichtigen.
- **Häuser 1 und 16 ohne Hochlast** (E15): wichtig für die Aufteilung nach Häusern.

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

### 3.3 Abfall nach dem Sprung im Klassenprofil
- Nach dem Sprung fällt der Median leicht (Hochlast EIN 1.756 → 1.592 W, Dauerlast EIN 30 → 21 W).
- **Physik:** Anlaufstrom von Kompressoren; taktende oder kurz laufende Geräte.
- **Methode:** Auswahleffekt (Regression zur Mitte). Weil der größte Sprung gewählt wird, wird bevorzugt ein Punkt gewählt, an dem zufälliges Rauschen den Sprung größer macht. Am stärksten bei kleinen Sprüngen (Dauerlast −27 %).
- **Warum wichtig:** Zeigt, dass man das eigene Verfahren kritisch betrachtet. Ein bis zwei Sätze.

### 3.4 Dauerlast ist die schwierigste Klasse
- Typischer Sprung im Gesamtsignal nur ca. 20–50 W; mindestens 25 % der Anker liegen auf Rauschen (25. Perzentil ca. 3 W).
- Erwartung für die Evaluation: niedrigste Erkennungsrate bei Dauerlast. Das vorher zu sagen und dann zu bestätigen, ist stärker als es nachträglich zu erklären.
- Zusammenhang mit E20 (Mindestsprunghöhe) und mit dem Praxistest (Monitor).

### 3.5 Events ohne sichtbaren Sprung
- 2,4–4,4 % der Events haben innerhalb der Toleranz keinen Sprung in passender Richtung, auch 2,4 % der Hochlast-Events (> 500 W).
- Vermutung: Ausfälle des Hauszählers von 24–120 s, die flach aufgefüllt wurden (E6).
- Als Einschränkung erwähnen, nicht untersucht.

---

## 4. Grenzen und Einschränkungen (Kapitel Diskussion)
- Zeitversatz der REFIT-Sensoren: Ankerung kann den falschen Sprung wählen, wenn ein anderes Gerät in ±16 s schaltet.
- Überlappende Events mit **verschiedenen** Ankern werden nicht erkannt (E19).
- Flackern um die Schwelle ohne Mindestdauer (E16) – falls bis zur Abgabe nicht umgesetzt.
- Gerätewechsel laut ReadMe nicht berücksichtigt (Haus 7 Kanal 3, Haus 10 Kanal 2).
- Haus 16 Fernseher: Schwelle grenzwertig.
- Lasttyp statt Gerät: Zwei Geräte desselben Typs an einer Messsteckdose sind nicht unterscheidbar (E2).
- Training nur auf REFIT (britische Haushalte, 2013–2015); Übertragbarkeit auf eigene Messung mit Shelly wird im Praxistest geprüft.

---

## 5. Abbildungen und Tabellen (Kandidaten)

| Nr. | Inhalt | Datei / Quelle | Kapitel |
|---|---|---|---|
| A1 | Wasserkocher-Vorgang mit Schwankungen und zweistufigem Ausschalten | reports/figures/event_house2_channel8.png | Implementierung (E16) |
| A2 | Histogramme mit gewählter Schwelle | reports/figures/histogram_house2.png | Implementierung (E16) |
| A3 | Versatz je Klasse (Balken) | neu erstellen aus reports/event_offset.txt | Implementierung (E18) |
| A4 | Klassenprofile vorher/nachher | class_profiles_unanchored.png, class_profiles_anchored.png | Implementierung (E18) |
| T1 | Rastervergleich 6/8/10/15 s | E7 | Implementierung |
| T2 | Lasttypen, Kanäle, Eventzahlen | E15/E16 | Implementierung |
| T3 | Versatz und Sprunghöhe je Klasse | E18 | Implementierung |
| T4 | Gemeinsame Anker nach Label-Kombination | E19 | Implementierung |

---

## 6. Kandidaten für „Eigene Leistungen und Beiträge" (3–5 Punkte, mit Prof. Rodner abstimmen)
Entwurf, wird mit dem Projekt weiterentwickelt. Jeder Punkt braucht später einen Verweis auf einen Abschnitt.
1. Aufbereitung von REFIT zu einem Datensatz für die Eventerkennung nach Lasttyp: Labels aus Gerätekanälen per Zustandswechsel, Ausrichtung der Fenster am Sprung im Gesamtsignal wie im späteren Betrieb, Bereinigung überlappender Events. (→ Implementierung, Datenaufbereitung)
2. Vergleich von LSTM, TCN und Tiny Transformer für Eventerkennung und Profil-Anomalieerkennung unter den Speicher- und Laufzeitgrenzen des ESP32-S3. (→ Evaluation)
3. Umsetzung auf dem ESP32-S3 mit lokaler Messsteckdose und Webseite, ohne Cloud. (→ Implementierung, Architektur)
4. Praxistest mit eigenen Messungen zur Prüfung der Übertragbarkeit von REFIT auf ein reales Messsystem. (→ Evaluation)

---

## 7. Merkliste für spätere Dokumente
- **Technologieauswahl:** vor dem Training schreiben (PyTorch vs. TensorFlow, TFLite Micro, Hardware, Übertragung E13).
- **Evaluationsprotokoll:** vor dem Training schreiben (Aufteilung nach Häusern, Metriken: Macro-F1, Accuracy ≥ 70 % (N7b), Fehlalarme ≤ 2/Tag (N6b), Laufzeitmessung nach Vorgabe).
- **Gliederung:** bald entwerfen und mit Prof. Rodner abstimmen.
- **docs/ai_usage.md:** beginnen (KI-Nutzung dokumentieren).