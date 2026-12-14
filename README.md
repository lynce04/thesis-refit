# thesis-refit

Code for the bachelor thesis **"Edge-basierte Geräte- und Anomalieerkennung – Vergleich kompakter Deep-Learning-Modelle auf einem ESP32-S3"** (HTW Berlin, Ingenieurinformatik).

Event detection by load type (high / continuous / motor load, on / off) in the household power signal: training on the REFIT dataset, deployment as INT8 model with TFLite Micro on an ESP32-S3, practical test with a Shelly Plug M Gen3.

## Setup

```
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

Tested with Python 3.14 and TensorFlow 2.22.0 on Windows 11.

## Data

REFIT Electrical Load Measurements, **cleaned version** (`CLEAN_REFIT_081116`), not included in this repository.
Place the files like this:

```
data/raw/CLEAN_REFIT_081116/CLEAN_House1.csv ... CLEAN_House21.csv
data/raw/CLEAN_READ_ME_081116.txt
data/raw/MetaData_Tables.xlsx
```

`data/` and `models/` are ignored by Git. Everything in them can be recreated with the scripts below.

## Pipeline

All commands are run **from the repository folder** with `python -m` (so that `src.common` can be imported):

| Step | Command | Output |
|---|---|---|
| 1. Map REFIT channels to load types | `python -m src.preprocessing.build_channel_map` | `data/processed/channel_map.csv` |
| 2. Build the event dataset (windows + labels) | `python -m src.preprocessing.build_event_dataset` | `data/processed/events_dataset.npz`, `events_metadata.csv` |
| 3. Split by house (train / val / test) | `python -m src.preprocessing.split_dataset` | `data/processed/split.npz`, `events_metadata_split.csv` |
| 4. Baseline (decision tree on the jump) | `python -m src.training.baseline` | printed Macro-F1 and confusion matrix |

Other scripts:

- `python -m src.training.smoke_test_tflite` – checks that LSTM, TCN and Transformer convert to pure INT8 TFLite (writes `models/smoke_*.tflite`).
- `python -m src.measurement.measure_shelly_rate <shelly_ip> [duration_s] [output_name]` – records the Shelly power value once per second into `data/raw/<output_name>.csv`.

## Structure

```
src/
  common/          shared settings and functions (grid, thresholds, event detection, anchoring)
  preprocessing/   pipeline: raw REFIT data -> train/val/test split
  training/        baseline, models, TFLite conversion
  measurement/     measurements with the Shelly Plug
  exploration/     one-off analyses behind the decisions in docs/decisions.md (not part of the pipeline)
docs/              decision log, requirements, evaluation protocol, outline, schedule, thesis notes (German)
reports/           figures and text outputs
```

Note: some scripts in `exploration/` still contain their own copies of older settings (see E9 in `docs/decisions.md`). They document how decisions were made and are kept unchanged on purpose.

## Documentation

- `docs/decisions.md` – all decisions with reasons and numbers (E1, E2, …)
- `docs/anforderungen.md` – requirements (F, N, R)
- `docs/evaluationsprotokoll.md` – how models are evaluated (fixed before training)
- `docs/zeitplan.md` – schedule
