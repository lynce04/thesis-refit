"""
Evaluate the practical test with own devices (evaluation protocol section 7, N7a, N7b).
Compares the real switching events (buttons + second Shelly) with the reports of the ESP32.
Usage: python -m src.practical_test.evaluate_practical_test <folder>
Example: python -m src.practical_test.evaluate_practical_test data/raw/Praxistest/zwischenstand
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

START = 1798370071          # official start: 27.12.2026, 12:14:31 (E39)
MAX_DELAY_S = 30            # a report counts if it comes at most 30 s after the switching (N1)
ON_W = 30                   # freezer compressor is on (same as ON_THRESHOLD_W in REFIT)
MIN_JUMP_W = 15             # same as in the firmware
CHECK_S = 40                # a button entry needs a real change of the power within +-40 s
CLOSE_S = 60                # another real event within 60 s = overlapping (E46)
THRESHOLDS = [0.0, 0.55]    # practical test ran with 0; 0.55 = "unknown" (E40)
LOAD = {"kettle": "high", "tv": "continuous", "freezer": "motor"}


def local(epoch):
    return pd.to_datetime(epoch, unit="s", utc=True).dt.tz_convert("Europe/Berlin").dt.strftime("%d.%m. %H:%M:%S")


def load(folder):
    newest = {name: max(Path(folder).glob(f"{name}*.csv"), key=lambda p: p.stat().st_mtime)
              for name in ("events", "grid", "truth")}
    events, grid, truth = (pd.read_csv(newest[n]) for n in ("events", "grid", "truth"))
    events[["load", "direction"]] = events["label"].str.extract(r"(\w+)_load_(on|off)")
    return events, grid, truth


def button_events(truth, grid):
    """Kettle and TV: entries of the web page, without double clicks and entries without any change of the power."""
    t = truth[truth["label"].str.match(r"(kettle|tv)_")].copy()
    t[["device", "direction"]] = t["label"].str.extract(r"(kettle|tv)_(on|off)")
    t = t[~((t["label"] == t["label"].shift()) & (t["epoch"].diff() < 5))]          # double click
    rest = (grid["power_w"] - grid["freezer_w"].fillna(0)).to_numpy()               # strip without the freezer
    time = grid["epoch"].to_numpy()
    real = []
    for e in t.itertuples():
        near = rest[np.abs(time - e.epoch) <= CHECK_S]
        rise = (near - np.minimum.accumulate(near)).max()                           # also a change in two small steps
        fall = (np.maximum.accumulate(near) - near).max()
        real.append((rise if e.direction == "on" else fall) >= MIN_JUMP_W)
    return t[real], t[~np.array(real)]


def freezer_events(grid):
    """Freezer: automatic, from the second Shelly."""
    g = grid.dropna(subset=["freezer_w"])
    on = g["freezer_w"].to_numpy() >= ON_W
    change = np.flatnonzero(on[1:] != on[:-1]) + 1
    return pd.DataFrame({"epoch": g["epoch"].to_numpy()[change], "device": "freezer",
                         "direction": np.where(on[change], "on", "off")})


def match(real, events):
    """Same direction and report 0-30 s after the switching; every event is used once, closest in time first."""
    pairs = [(abs(e.anchor_epoch - r.epoch), r.Index, e.Index) for r in real.itertuples() for e in events.itertuples()
             if r.direction == e.direction and 0 <= e.report_epoch - r.epoch <= MAX_DELAY_S]
    partner, used = {}, set()
    for _, r, e in sorted(pairs):
        if r not in partner and e not in used:
            partner[r] = e
            used.add(e)
    return partner


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    events, grid, truth = load(folder)
    buttons, wrong = button_events(truth[truth["epoch"] >= START], grid)
    real = pd.concat([buttons[["epoch", "device", "direction"]], freezer_events(grid[grid["epoch"] >= START])])
    real = real.sort_values("epoch").reset_index(drop=True)
    events = events[events["anchor_epoch"] >= START].reset_index(drop=True)
    days = (grid["epoch"].max() - START) / 86400

    partner = match(real, events)
    real["true_load"] = real["device"].map(LOAD)
    idx = real.index.map(partner)
    for col in ("load", "prob", "jump_w", "report_epoch"):
        real[col] = [events.at[int(i), col] if pd.notna(i) else np.nan for i in idx]
    real["load"] = real["load"].where(real["load"].notna(), "missed")
    gap = np.minimum(real["epoch"].diff().fillna(1e9), -real["epoch"].diff(-1).fillna(-1e9))
    real["overlap"] = gap <= CLOSE_S
    real.insert(0, "time", local(real["epoch"]))
    false = events[~events.index.isin(partner.values())].copy()
    false.insert(0, "time", local(false["anchor_epoch"]))

    name = folder.name
    real.to_csv(f"reports/practical_test_{name}_events.csv", index=False)
    false.to_csv(f"reports/practical_test_{name}_false.csv", index=False)

    print(f"{days:.1f} days, {len(real)} real switching events, {len(events)} reports")
    print("ignored button entries (no change of the power):",
          ", ".join(f"{t} {l}" for t, l in zip(local(wrong["epoch"]), wrong["label"])) or "none")
    summary = []
    for t in THRESHOLDS:
        shown = real["load"].where((real["load"] == "missed") | (real["prob"] >= t), "unknown")
        table = pd.crosstab(real["true_load"], shown).reindex(
            index=["high", "continuous", "motor"], columns=["high", "continuous", "motor", "unknown", "missed"], fill_value=0)
        right = shown == real["true_load"]
        per_load = right.groupby(real["true_load"]).mean()
        print(f"\nthreshold {t}: rows = real load type, columns = report\n{table.to_string()}")
        print(f"correct load type: {right.mean():.1%} of all events | "
              + ", ".join(f"{k} {per_load[k]:.0%}" for k in table.index) + f" | mean of the 3 types {per_load.mean():.1%}")
        print(f"single events {right[~real['overlap']].mean():.1%} ({(~real['overlap']).sum()}), "
              f"overlapping {right[real['overlap']].mean():.1%} ({real['overlap'].sum()})")
        wrong_reports = false[false["prob"] >= t]
        print(f"false reports: {len(wrong_reports)} = {len(wrong_reports) / days:.1f} per day")
        summary.append({"threshold": t, "days": days, "events": len(real), "correct": right.mean(),
                        **{k: per_load[k] for k in table.index}, "mean_of_types": per_load.mean(),
                        "missed": (shown == "missed").mean(), "false_per_day": len(wrong_reports) / days})
    delay = (real["report_epoch"] - real["epoch"]).dropna()
    print(f"\nreport delay: median {delay.median():.0f} s, max {delay.max():.0f} s")
    pd.DataFrame(summary).round(4).to_csv(f"reports/practical_test_{name}_summary.csv", index=False)
