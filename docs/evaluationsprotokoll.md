# Evaluationsprotokoll

**Stand:** 28.12.2026, v4.1 – **jeweils vor dem ersten Training festgelegt** (Aufgabe 1: v3, Aufgabe 2: v4)
**Zweck:** Hier steht, *wie* getestet wird, bevor Ergebnisse vorliegen. So kann niemand später sagen, der Test wurde passend zu den Ergebnissen gewählt.
**Regel für Änderungen:** Jede spätere Änderung wird unten im Änderungsprotokoll mit Datum und Grund eingetragen. Nichts wird still geändert.

Bezug: Anforderungen F1–F8, N1–N10 (anforderungen.md), Entscheidungen E1–E23 (decisions.md).

---

## 1. Aufteilung der Daten nach Häusern

### 1.1 Regel
- Aufgeteilt wird nach **Häusern**, nicht nach einzelnen Fenstern. Grund: Fenster aus demselben Haus sind sich sehr ähnlich (gleiche Geräte, gleiche Grundlast). Lägen sie in Training und Test, wäre das Ergebnis zu gut. Das Modell soll aber in einem **fremden** Haushalt funktionieren (Praxistest).
- Validierung und Test müssen alle 6 Klassen enthalten. Haus 1 und 16 (keine Hochlast) und Haus 10 (keine Dauerlast) kommen deshalb ins Training.
- Auswahl: Unter den übrigen Häusern wurden die Kombinationen gewählt, deren Anteil an jeder Klasse am nächsten an 20 % (Test) bzw. 15 % (Validierung) liegt. Die Auswahl nutzt **nur die Klassenzahlen**, keine Modellergebnisse.

### 1.2 Ergebnis (Grundlage: data/processed/events_metadata.csv, 803.052 Fenster)

| Teil | Häuser | Fenster | Anteil je Klasse |
|---|---|---|---|
| Training | 1, 2, 5, 6, 9, 10, 11, 12, 15, 16, 17, 18, 20 | 528.589 | 65–66 % |
| Validierung | 3, 4, 13 | 114.702 | 14–15 % |
| Test | 7, 8, 19, 21 | 159.761 | 19–20 % |

(REFIT hat kein Haus 14.)

Fenster je Klasse:

| Teil | cont_off | cont_on | high_off | high_on | motor_off | motor_on |
|---|---|---|---|---|---|---|
| Training | 16.067 | 17.092 | 46.525 | 45.615 | 183.947 | 219.343 |
| Validierung | 3.723 | 3.961 | 10.165 | 10.107 | 38.965 | 47.781 |
| Test | 4.763 | 4.990 | 14.032 | 13.744 | 54.339 | 67.893 |

### 1.3 Was mit den Testhäusern passieren darf
- **Nie** für Training, Normalisierung, Schwellenwahl, Auswahl von Hyperparametern oder Modellauswahl.
- Der Test wird **einmal am Ende** für die ausgewählten Modelle ausgewertet.
- Alles, was eingestellt wird (Hyperparameter, Schwellen, Anzahl Punkte nach dem Sprung), wird **auf der Validierung** entschieden.
- Umsetzung: Die Hausliste steht fest im Code (ein Skript zur Aufteilung, in Git), damit sie reproduzierbar ist (N10).

## 2. Vorverarbeitung für das Training
- Alle Werte, die aus Daten berechnet werden (z. B. Skalierungsfaktor, Grenze für Ausreißer), werden **nur aus dem Training** berechnet und dann unverändert auf Validierung, Test und den ESP32 angewendet.
- **Normalisierung (festgelegt, v3):** (1) von jedem Fenster den Mittelwert der 6 Punkte vor dem Sprung abziehen (Grundlast entfernen); (2) **vorzeichenbehaftete Log-Stauchung** `sign(x) · ln(1 + |x| / 10 W)`; (3) durch einen festen Faktor aus dem Training teilen (99,9-%-Wert der Beträge nach Schritt 2) und auf [−1, 1] begrenzen. Gleiche Rechnung auf dem ESP32 (E27).
- **Ausreißer:** durch Schritt (3) der Normalisierung begrenzt (Messfehler bis 65 kW, E20).
- **Klassenungleichgewicht (festgelegt):** Gewichtete Verlustfunktion (Gewicht ~ 1 / Klassenhäufigkeit im Training, z. B. über `class_weight`). Ein Fehler bei einer seltenen Klasse kostet dadurch mehr. Daten werden nicht weggeworfen. Test und Validierung bleiben unverändert (echte Verteilung).

## 3. Aufgabe 1: Eventerkennung

### 3.1 Metriken
- **Hauptmetrik: Macro-F1** über die 6 Klassen (N4). Grund: Jede Klasse zählt gleich, auch die seltene Dauerlast. Die Accuracy wäre durch Motorlast (76 %) dominiert.
- Zusätzlich je Klasse: Precision, Recall, F1.
- **Verwechslungsmatrix** – besonders beachten: Dauerlast ↔ Motorlast (E23) und Motorlast EIN → Hochlast (Anlaufspitze, E23).
- Accuracy nur als Zusatzangabe.

### 3.2 Referenzverfahren (Baseline, N4)
- **Einfache Regel** auf Sprunghöhe und Richtung: Richtung aus dem Vorzeichen des Sprungs, Lasttyp über Schwellen auf die Sprunghöhe. Die Schwellen werden **auf dem Training** bestimmt (z. B. mit einem Entscheidungsbaum der Tiefe 2 auf die Sprunghöhe). Das zeigt, wie viel die Modelle mehr können als „nur die Höhe anschauen".

### 3.3 Modelle und faire Bedingungen
- Verglichen werden LSTM, TCN, Tiny Transformer.
- **Gleiches Budget (festgelegt):** **20 Versuche je Modelltyp**, zufällig gezogen aus einem vorher festgelegten Suchraum (z. B. Anzahl Schichten, Filter/Einheiten, Lernrate). Der Suchraum wird vor dem Start im Code festgehalten. Die Versuche laufen automatisch in einer Schleife; gleicher Seed für die Ziehung.
- **Größengrenze zuerst:** Nur Varianten, die N3b erfüllen (INT8 ≤ 1 MB Flash, Tensor Arena ≤ 256 KB), kommen in die Auswahl.
- Auswahl je Modelltyp nach **Macro-F1 auf der Validierung**.
- **Zufall:** Die ausgewählte Variante wird mit **3 festen Seeds** trainiert. Berichtet wird Mittelwert ± Standardabweichung (N10).

### 3.4 Experiment „Punkte nach dem Sprung" (E12)
- n = 1, 2, 3, 4 Punkte nach dem Sprung, für jedes Modell, **auf der Validierung**.
- Entscheidung: Bringt n = 3 oder 4 deutlich mehr Macro-F1 als n = 2, wird N1 neu abgewogen. „Deutlich" = **mindestens 3 Prozentpunkte Macro-F1** (festgelegt).
- Auf dem Test nur das gewählte n.

### 3.5 Sprünge ohne passendes Gerät (E21) – festgelegt
- **Variante B (Pflicht):** Sicherheitsschwelle. Ist die höchste Klassenwahrscheinlichkeit kleiner als eine Schwelle t, meldet das System „unbekannt" (F2). t wird **auf der Validierung** gewählt. Berichtet werden Macro-F1 der sicher gemeldeten Fenster und der Anteil „unbekannt" (Abdeckung) für das gewählte t, zusätzlich als Kurve über t.
- **Variante A (geplante Erweiterung):** 7. Klasse „andere" aus Sprüngen ≥ 15 W ohne gelabeltes Event in ±2 Punkten (zufällige Stichprobe). Wird nur umgesetzt, wenn der Zeitplan es erlaubt; **Entscheidung bis 20.12.2026**. Dann zusätzlich: Fehlmeldungen pro Tag in den Testhäusern.

## 4. Quantisierung und Ausführung auf dem ESP32-S3
- **Quantisierungsverlust (N5):** Macro-F1 auf dem Test für Gleitkommamodell (PC) und INT8-Modell (PC). Ziel: höchstens 3 Prozentpunkte Verlust.
- **Gleiches Verhalten auf dem Gerät:** Eine feste Stichprobe von Testfenstern (z. B. 1.000) läuft auf dem ESP32 und auf dem PC mit demselben INT8-Modell. Berichtet wird der Anteil gleicher Vorhersagen (Ziel: 100 %).

## 5. Ressourcen und Laufzeit (Vorgabe Prof. Rodner, N2, N3)
- **Testhardware angeben:** ESP32-S3-DevKitC-1 N16R8, Taktfrequenz, Versionen von Framework, Compiler und TFLite Micro.
- **Laufzeit:** pro Modell 1 Aufwärmdurchlauf (wird **nicht** gezählt), danach 100 Durchläufe. Berichtet wird der **Median** (dazu 25.–75. Perzentil).
- Gemessen wird: Inferenz eines Fensters, gesamte Verarbeitung eines neuen Messwerts mit beiden Modellen (N2 < 1 s).
- Speicher: Modellgröße im Flash, Größe der Tensor Arena, freier Heap im Betrieb (N3a, N3b).
- Laufzeiten auf dem PC werden nur zur Orientierung berichtet, mit Angabe von CPU und Version.

## 6. Aufgabe 2: Profil-Anomalieerkennung (festgelegt am 27.12.2026, vor dem ersten Training)
- **Wahrheit:** annotierte REFIT-Anomalien (Rashid et al. 2019, REFIT_anomalies.csv). Nur Status „S“ (sicher); Zeiten mit „NS“ (unsicher, meist hängender Sensor) werden ausgeschlossen, ebenso zwei Einträge mit Ende vor Anfang. Nur Kühlgeräte (249 der 260 sicheren Anomalien).
- **Signal: nachgebaute Steckdosenleiste** = ein Kühlgerät + Fernseher + Wasserkocher desselben Hauses, soweit vorhanden (Kanäle addiert). Grund: Der ESP32 misst eine Leiste, kein ganzes Haus. Je Kühlgerät eine eigene Leiste. Grenze: aus Einzelkanälen zusammengesetzt, nicht echt gemessen.
- **Fenster: 60 min mit 60 Minutenwerten** (in einer Vorprüfung mit einem einfachen Merkmal auf den Häusern 3, 16, 20 in allen fünf Fällen besser als 30 min; Minutenwerte, weil der Score laut F3 einmal pro Minute aktualisiert wird). Abstand zwischen Fenstern: Training 30 min, Validierung und Test 10 min (weniger fast gleiche Fenster).
- **Label:** 1 = Fenster liegt ganz in einer Anomalie dieses Kühlgeräts, 0 = berührt keine; teilweise überlappende Fenster werden ausgeschlossen.
- **Aufteilung:** dieselben Häuser wie Aufgabe 1. Autoencoder: Training nur mit Fenstern ohne Anomalie.
- **Normalisierung:** ln(1 + P / 10 W), geteilt durch den 99,9-%-Wert des Trainings, begrenzt auf 0 … 1 (keine Grundlast abziehen: ein dauerhaft laufendes Gerät ist hier gerade die Auffälligkeit).
- **Referenzverfahren:** (1) **Z-Score** des Fenstermittelwerts gegen die 7 Tage davor (N6a); (2) **Laufzeitgrenze**: Minuten ohne Unterbrechung mit mindestens 30 W.
- **Modell:** ein TCN (E34, E37). Zuerst als **Autoencoder** auf normalen Fenstern (Score = Rekonstruktionsfehler). **Vorab festgelegter Ersatz:** Übertrifft er den Z-Score auf der Validierung nicht, wird das TCN stattdessen **überwacht** mit den annotierten Trainingsanomalien trainiert (Score = Wahrscheinlichkeit „Anomalie“).
- **Hauptmetrik: PR-AUC** über alle Fenster (N6a), zusätzlich je Leiste. Zufallsniveau = Anteil der Anomalien.
- **Schwelle für Hinweise (N6b):** auf der Validierung so, dass höchstens 2 falsche Hinweise pro Tag und Leiste entstehen. Ein Hinweis = ununterbrochene Folge von Fenstern über der Schwelle. Berichtet wird dazu der Anteil gefundener Anomalien (mindestens ein Fenster über der Schwelle).
- **3 Seeds**, Auswahl nur auf der Validierung, **Test einmal am Ende**.
- **Ergänzt am 28.12.2026, vor dem Test:** Der Ersatzfall ist eingetreten (überwachtes TCN, höchstens 48 Trainingsfenster je Anomalie, E41). Auf dem Test werden einmal ausgewertet: Z-Score, Laufzeitgrenze, TCN als Gleitkomma- und als INT8-Modell mit je 3 Seeds. **Alle Schwellen kommen aus der Validierung** und werden für den Test nicht angepasst. Der INT8-Verlust in PR-AUC wird berichtet; der Zielwert aus N5 gilt nur für Macro-F1 (Aufgabe 1).
- **Bekannte Schwäche:** 55 der 59 sicheren Anomalien der Validierung stammen aus Haus 3.

## 7. Praxistest mit eigenen Geräten (N7a, N7b)
- **Aufbau:** Wasserkocher (Tristar PD-9056W), Fernseher (LG 43LX310C) und Gefriertruhe (Bomann) über eine Mehrfachsteckdose an einer Shelly; Gefriertruhe zusätzlich über eine zweite Shelly direkt vor dem Gerät (E14, E22, E23).
- **Dauer:** 5–7 Tage.
- **Modell:** das auf REFIT ausgewählte INT8-Modell, **ohne** Nachtraining auf eigenen Daten (R3).
- **Wahrheit (Grundwahrheit):** Protokoll mit Uhrzeit jedes Schaltvorgangs von Wasserkocher und Fernseher; Gefriertruhe automatisch über die zweite Shelly; Deckelöffnungen notieren; Ausfälle der Shelly-Verbindung protokollieren.
- **Zuordnung:** Eine Meldung zählt zu einem echten Schaltvorgang, wenn die **Richtung stimmt** und sie **höchstens 30 s danach** kommt (N1). Jeder echte Schaltvorgang wird höchstens einer Meldung zugeordnet.
- **Berichtet wird:**
  - Verwechslungsmatrix je Lasttyp (N7a),
  - Anteil richtig erkannter Lasttypen (Ziel ≥ 70 %, N7b),
  - verpasste Schaltvorgänge,
  - Fehlmeldungen pro Tag (Meldungen ohne echten Schaltvorgang),
  - gemessene Meldezeit (Median).

## 8. Was am Ende berichtet wird
- Eine Tabelle pro Aufgabe: Baseline und 3 Modelle mit Macro-F1 (Mittelwert ± Std. über 3 Seeds), Größe, Laufzeit auf dem ESP32.
- Verwechslungsmatrizen (REFIT-Test und Praxistest).
- Tabelle „Anforderungen erfüllt?" für alle F/N mit Messwert.

---

## Offene Punkte
- E21 Variante A (Klasse „andere“): beschlossen (21.12.2026), Umsetzung nach Aufgabe 2.

## Änderungsprotokoll
| Datum | Änderung | Grund |
|---|---|---|
| 13.12.2026 | Entwurf v1 | – |
| 13.12.2026 | v2: Normalisierung, gewichtete Verlustfunktion, 20 Versuche je Modell, Schwelle 3 Prozentpunkte (E12), E21 Variante B fest + A optional | Entscheidung vor dem Training |
| 16.12.2026 | v3: Normalisierung um Log-Stauchung ergänzt (E27) | Vor dem Training festgestellt: Bei linearer Skalierung entspricht eine INT8-Stufe ca. 32 W; der Median-Sprung der Dauerlast läge bei nur 2,2 Stufen. Keine Modellergebnisse gesehen. |
| 27.12.2026 | v4: Abschnitt 6 (Aufgabe 2) vollständig festgelegt | Vor dem ersten Training der Anomaliemodelle. Bekannt waren nur die Annotationen und eine Vorprüfung mit einfachen Merkmalen auf den Häusern 3, 16, 20; Messdaten der Testhäuser nicht angesehen. |
| 28.12.2026 | v4.1: Abschnitt 6 für den Test präzisiert (Ersatzfall eingetreten, Schwellen aus der Validierung, INT8) | Vor dem Test. Bekannt waren nur Ergebnisse der Validierung; Messdaten der Testhäuser nicht angesehen. |
