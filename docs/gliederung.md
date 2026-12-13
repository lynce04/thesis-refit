# Gliederung – Entwurf für das Treffen mit Prof. Rodner

**Titel:** Edge-basierte Geräte- und Anomalieerkennung – Vergleich kompakter Deep-Learning-Modelle auf einem ESP32-S3
**Stand:** 13.12.2026, Entwurf v1
**Sprache / Format:** Deutsch, LaTeX (HTW-Thesis-Vorlage)

In Klammern: wo das Material schon liegt (E = decisions.md, N = thesis_notizen.md, A = anforderungen.md).
Seitenzahlen sind grobe Schätzungen (gesamt ca. 50–60 Seiten ohne Anhang).

---

## 1 Einführung (ca. 4 S.)
1.1 Motivation – Stromverbrauch im Haushalt sichtbar machen, ohne Cloud
1.2 Zielsetzung und Fragestellung
  - Welches kompakte Modell (LSTM, TCN, Tiny Transformer) erkennt Schaltvorgänge und ungewöhnliche Profile am besten – unter den Grenzen eines ESP32-S3?
1.3 **Eigene Leistungen und Beiträge** (3–5 Punkte, jeweils mit Verweis auf ein späteres Kapitel) (N6)
1.4 Aufbau der Arbeit

## 2 Grundlagen und verwandte Arbeiten (ca. 8 S.)
2.1 Lastüberwachung im Haushalt: Gesamtsignal vs. Einzelmessung, eventbasierte Erkennung
2.2 Lasttypen und ihre Leistungsverläufe: Hochlast, Dauerlast, Motorlast (E2)
2.3 Kompakte Modelle für Zeitreihen: LSTM, TCN, Transformer (nur das Nötige)
2.4 Maschinelles Lernen auf Mikrocontrollern: Quantisierung, Speicher- und Laufzeitgrenzen
2.5 Anomalieerkennung in Verbrauchsprofilen
2.6 Verwandte Arbeiten und Abgrenzung

## 3 Anforderungsanalyse (ca. 4 S.)
3.1 Anwendungsszenario und Systemkontext
3.2 Funktionale Anforderungen F1–F8 (A)
3.3 Nicht-funktionale Anforderungen N1–N10 (A) – u. a. Meldezeit ≤ 30 s → höchstens 2 Punkte nach dem Sprung (E12)
3.4 Randbedingungen R1–R4 (A)

## 4 Technologieauswahl (ca. 7 S.) – jeweils Alternativen gegen die Anforderungen
4.1 Datensatz: REFIT vs. UK-DALE, REDD u. a.
4.2 Mikrocontroller: ESP32-S3 vs. Alternativen (z. B. STM32, RP2040, Raspberry Pi) (E11)
4.3 Messsteckdose: Shelly Plug M Gen3 vs. Alternativen; lokaler Betrieb ohne Cloud (E8, N8.1)
4.4 ML-Framework und Laufzeitumgebung: TensorFlow/TFLite Micro vs. PyTorch-Wege vs. Edge Impulse
4.5 Übertragung zur Webseite: Polling vs. Server-Sent Events / WebSocket (E13)
4.6 Testgeräte für den Praxistest, ausgewählt anhand von Messungen (E14, E22, E23, N8.3)

## 5 Systemarchitektur (ca. 4 S.)
5.1 Gesamtsystem: Shelly → ESP32-S3 (Sprungerkennung + Modell) → Webseite
5.2 Datenfluss im Betrieb: Raster 8 s, Sprung ≥ 15 W, Fenster 6 + 1 + 2 Punkte
5.3 Gleiche Regeln in Training und Betrieb (E18, E20, N2.3) – zentrales Architekturprinzip
5.4 Zwei Aufgaben auf demselben Signal: Eventerkennung und Profil-Anomalieerkennung

## 6 Implementierung (ca. 10 S.)
6.1 Datenaufbereitung REFIT: Raster, Lücken, Zuordnung der Kanäle zu Lasttypen (E5–E7, E15)
6.2 Event-Datensatz: Labels per Zustandswechsel, Ankerung am Sprung, gemeinsame Anker, Mindestsprung, Datenfluss (E16–E20, N2)
6.3 Profil-Datensatz für die Anomalieerkennung
6.4 Modelle und Training (inkl. Klassenungleichgewicht, Klasse „andere" (E21))
6.5 Quantisierung und Portierung auf den ESP32-S3
6.6 Firmware: Abfrage der Shelly, Fehlerbehandlung, Inferenz
6.7 Webseite

## 7 Evaluation (ca. 10 S.)
7.1 Testhardware und Versuchsaufbau (N8)
7.2 Evaluationsprotokoll: Aufteilung nach Häusern, Metriken (Macro-F1, Verwechslungsmatrix, Fehlalarme/Tag), Laufzeit als Median mehrerer Läufe ohne ersten Lauf
7.3 Eventerkennung auf REFIT: Vergleich der Modelle und Referenzverfahren; Experiment Punkte nach dem Sprung (E12)
7.4 Profil-Anomalieerkennung auf REFIT
7.5 Ressourcen auf dem ESP32-S3: Flash, RAM, Laufzeit
7.6 Praxistest mit eigenen Geräten (5–7 Tage)
7.7 Erfüllung der Anforderungen (Tabelle F/N → erfüllt ja/nein)

## 8 Diskussion und Grenzen (ca. 3 S.)
- z. B. Dauerlast ↔ Motorlast, Anlaufspitzen, Geräte ohne eigenen Kanal in REFIT, Übertragbarkeit REFIT → eigene Messung (N3, N4)

## 9 Fazit und Ausblick (ca. 2 S.)

## Anhang
- Repository (README, requirements), zusätzliche Tabellen und Abbildungen
- Eigenständigkeitserklärung (KI kennzeichnungspflichtig)

---

## Fragen an Prof. Rodner für das Treffen
1. Passt die Reihenfolge Grundlagen → Anforderungen → Technologieauswahl → Architektur → Implementierung → Evaluation so?
2. Diskussion als eigenes Kapitel oder als letzter Abschnitt der Evaluation?
3. Umfang: Sind zwei Aufgaben (Eventerkennung **und** Anomalieerkennung) realistisch, oder soll der Schwerpunkt auf der Eventerkennung liegen?
4. Verwandte Arbeiten in den Grundlagen (2.6) oder als eigenes Kapitel?
5. Erwartete Seitenzahl?
6. Testgeräte kurz zeigen: Wasserkocher 2.085 W, Fernseher 45 W, Gefriertruhe 70 W (Monitor mit 11 W war zu klein) – nur zur Info.
