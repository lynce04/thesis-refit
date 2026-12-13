# Zeitplan

**Abgabe der Arbeit:** 01.02.2027
**Ziel:** Projekt (Code, Modelle, ESP32, Praxistest) bis **31.12.2026** fertig → Januar nur Schreiben und Korrekturen.
**Stand:** 13.12.2026

Es bleiben 18 Tage. Das ist sehr knapp. Deshalb gilt:
- **Aufgabe 1 (Eventerkennung) hat Vorrang.** Sie muss vollständig fertig sein (REFIT, ESP32, Praxistest).
- **Aufgabe 2 (Anomalieerkennung)** wird so weit gemacht, wie Zeit bleibt. Umfang im Treffen mit Prof. Rodner klären (Frage 3 der Gliederung).
- Der **Praxistest läuft allein** auf dem ESP32. Er darf in den Januar hineinlaufen, während schon geschrieben wird.
- Kleine Suche nach Hyperparametern; ein Framework; keine Extras.

## Woche 1 (14.–20.12.): Modelle auf dem PC

| Tag | Aufgabe | Ergebnis |
|---|---|---|
| Mo 14.12. | Offene Punkte Evaluationsprotokoll + E21 entscheiden; Framework wählen (Technologieauswahl ML) | Regeln fest |
| Mo 14.12. | Skript Aufteilung nach Häusern + Baseline (Regel auf Sprunghöhe) | erste Zahl: Macro-F1 Baseline |
| Di 15.12. | Trainings-Pipeline + erstes Modell (TCN) | erstes Modell trainiert |
| Mi 16.12. | LSTM + Tiny Transformer; Experiment n = 1–4 (E12) | alle 3 Modelle laufen |
| Do 17.12. | Auswahl auf Validierung, 3 Seeds, einmal Test | Ergebnistabelle Aufgabe 1 |
| Fr 18.12. | INT8-Quantisierung, Größe prüfen (N3b), Verlust prüfen (N5) | INT8-Modelle |
| Sa–So 19.–20.12. | ESP32: Toolchain + TFLite Micro, ein Modell läuft auf dem Gerät, Laufzeitmessung (Median, ohne ersten Lauf) | Laufzeit- und Speicherzahlen |
| (diese Woche) | Treffen mit Prof. Rodner: Gliederung, Umfang Aufgabe 2 | Gliederung abgestimmt |

## Woche 2 (21.–27.12.): ESP32 live

| Tag | Aufgabe | Ergebnis |
|---|---|---|
| Mo 21.12. | Firmware: Shelly abfragen (8 s), Fehlerbehandlung, Raster, Sprung ≥ 15 W finden, Fenster bilden | Sprünge werden live erkannt |
| Di 22.12. | Modell in die Firmware, Ereignisliste | Ereignisse live mit Lasttyp |
| Mi 23.12. | Einfache Webseite (aktuelle Leistung, letzte Ereignisse) | F1, F5 erfüllt |
| Do 24.12. | Geräte aufbauen (Mehrfachsteckdose, zweite Shelly an der Truhe), 1 Tag Probelauf | Aufbau funktioniert |
| **Fr 25.12.** | **Start Praxistest (7 Tage, bis ca. 01.01.)** – Schaltvorgänge protokollieren | läuft allein |
| 25.–27.12. | Aufgabe 2 auf dem PC: Daten, Z-Score-Referenz, ein Modell | erste Zahlen Aufgabe 2 |

## Woche 3 (28.–31.12.): Abschluss

| Tag | Aufgabe | Ergebnis |
|---|---|---|
| 28.–30.12. | Aufgabe 2 fertig (soweit möglich); README und Repo aufräumen (N10) | Repo vollständig |
| 31.12. | **Projekt-Ende:** alle Zahlen, Abbildungen, Tabellen gesichert | Material für das Schreiben |
| 01.–02.01. | Praxistest beenden und auswerten | Verwechslungsmatrix Praxistest |

## Januar: Schreiben
- Kapitel 3–6 können sofort geschrieben werden (Material in decisions.md und thesis_notizen.md).
- Evaluation nach Auswertung des Praxistests.
- Puffer für Korrekturen bis 01.02.2027.

## Wenn es zeitlich nicht reicht (Reihenfolge der Kürzungen)
1. Aufgabe 2 nur auf REFIT (PC), nicht auf dem ESP32.
2. Webseite nur minimal (Liste der Ereignisse, keine Graphen).
3. Praxistest 5 statt 7 Tage.
4. Weniger Seeds / kleinere Hyperparametersuche.
Aufgabe 1 auf REFIT + ESP32 + Praxistest wird **nicht** gekürzt.
