"""
Task 2: build 60-min power profiles of a virtual power strip and label them with the REFIT anomalies.

Virtual strip = one cooling appliance + television + kettle of the same house (channels added up),
because the ESP32 measures a power strip and not a whole house. One strip per cooling appliance.
Labels: annotated anomalies by Rashid et al. (2019), only status "S" (sure).
  1 = window lies completely inside an anomaly of this cooling appliance
  0 = window does not touch any annotation of this appliance
  windows that touch an anomaly only partly, or an "NS" (not sure) period, are dropped.
Usage: python -m src.preprocessing.build_profile_dataset <train|val|test>
"""
import os
import re
import sys

import numpy as np
import pandas as pd

from src.common.event_utils import to_grid

HOUSES = {                                        # same houses as task 1 (split_dataset.py)
    "train": [1, 2, 5, 6, 9, 10, 11, 12, 15, 16, 17, 18, 20],
    "val": [3, 4, 13],
    "test": [7, 8, 19, 21],
}
WINDOW_MIN = 60                                   # 60 values of 1 min
STEP_MIN = {"train": 30, "val": 10, "test": 10}   # distance between two windows
ON_W = 30.0                                       # "something is running" (motor load threshold, E16)
Z_DAYS = 7                                        # history of the z-score baseline
ANOMALIES = "data/raw/refit_anomalies/REFIT_anomalies.csv"


def cooling_kind(name):
    """'Fridge-Freezer_1' -> ('fridge freezer', 1); 'ChestFreezer' -> ('freezer', 0); others -> (None, 0)"""
    n = name.lower().replace("firdge", "fridge")
    number = re.search(r"_(\d+)$", n)
    has_fridge, has_freezer = "fridge" in n, "freezer" in n
    kind = "fridge freezer" if has_fridge and has_freezer else "fridge" if has_fridge else "freezer" if has_freezer else None
    return kind, int(number.group(1)) if number else 0


def load_anomalies():
    a = pd.read_csv(ANOMALIES, index_col=0)
    for column in ("start_anomaly", "end_anomaly"):
        a[column] = pd.to_datetime(a[column], format="%d/%m/%Y %H:%M")
    a["Status"] = a["Status"].str.strip()
    return a[a["end_anomaly"] > a["start_anomaly"]]          # two entries end before they start


def annotated_channel(row, cooling):
    """channel number of the annotated appliance, or None if it is not a cooling appliance"""
    kind, number = cooling_kind(row["Appliance"])
    candidates = [c for c, k in cooling if k == kind]
    if not candidates:
        return None
    return candidates[number - 1] if number else candidates[0]


def build_house(house, step, channel_map, anomalies):
    m = channel_map[channel_map["house_number"] == house]
    used = m[m["load_type"] != "excluded"]
    cooling = [(c, cooling_kind(n)[0]) for c, n in zip(used["channel_num"], used["name"]) if cooling_kind(n)[0]]
    tv = used[used["name"].str.contains("tele|tv", case=False)]["channel_num"].tolist()[:1]
    kettle = used[used["name"].str.contains("kettle", case=False)]["channel_num"].tolist()[:1]
    others = [f"Appliance{c}" for c in tv + kettle]

    columns = [f"Appliance{c}" for c, _ in cooling] + others
    df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv",
                     usecols=["Time"] + columns, parse_dates=["Time"]).set_index("Time").astype("float32")
    minute = to_grid(df).resample("1min").mean()             # same 8-s grid as task 1, then 1-min mean

    own = anomalies[anomalies["House_No"] == house]
    parts = []
    for channel, kind in cooling:
        strip = minute[[f"Appliance{channel}"] + others].sum(axis=1, min_count=1 + len(others))
        sure = np.zeros(len(strip), dtype=bool)
        unsure = np.zeros(len(strip), dtype=bool)
        for _, row in own.iterrows():
            if annotated_channel(row, cooling) != channel:
                continue
            inside = (strip.index >= row["start_anomaly"]) & (strip.index <= row["end_anomaly"])
            if row["Status"] == "S":
                sure |= inside
            else:
                unsure |= inside

        values = strip.to_numpy()
        # baseline 1: z-score of the window mean against the 7 days before the window
        mean = strip.rolling(WINDOW_MIN, min_periods=WINDOW_MIN).mean()
        past = mean.shift(WINDOW_MIN).rolling(Z_DAYS * 1440, min_periods=1440)
        z = ((mean - past.mean()) / past.std().clip(lower=1.0)).to_numpy()
        # baseline 2: minutes without a break in which the strip is at least ON_W (runtime limit)
        on = values >= ON_W
        index = np.arange(len(on))
        runtime = index - np.maximum.accumulate(np.where(on, -1, index))

        ends = np.arange(WINDOW_MIN - 1, len(values), step)
        X = values[ends[:, None] + np.arange(-WINDOW_MIN + 1, 1)]
        share = np.concatenate([[0], np.cumsum(sure)])
        share = (share[ends + 1] - share[ends + 1 - WINDOW_MIN]) / WINDOW_MIN
        doubt = np.concatenate([[0], np.cumsum(unsure)])
        doubt = doubt[ends + 1] - doubt[ends + 1 - WINDOW_MIN]
        keep = ~np.isnan(X).any(axis=1) & ~np.isnan(z[ends]) & (doubt == 0) & ((share == 0) | (share == 1))
        ends = ends[keep]
        parts.append({"X": X[keep].astype(np.float32), "y": (share[keep] == 1).astype(np.int8),
                      "house": np.full(len(ends), house), "channel": np.full(len(ends), channel),
                      "end": strip.index[ends].to_numpy(), "z": z[ends].astype(np.float32),
                      "runtime": runtime[ends].astype(np.int32)})
        print(f"house {house:2d} {kind:14s} (channel {channel}) + {len(others)} others: "
              f"{len(ends):6d} windows, {int(parts[-1]['y'].sum()):5d} anomalous", flush=True)
    return parts


if __name__ == "__main__":
    split = sys.argv[1]
    houses = HOUSES[split]
    if len(sys.argv) > 2:                                    # optional: only some houses, e.g. 1,2,6
        houses = [int(h) for h in sys.argv[2].split(",")]
    channel_map = pd.read_csv("data/processed/channel_map.csv")
    anomalies = load_anomalies()
    parts = []
    for house in houses:
        parts += build_house(house, STEP_MIN[split], channel_map, anomalies)
    data = {key: np.concatenate([p[key] for p in parts]) for key in parts[0]}
    os.makedirs("data/processed", exist_ok=True)
    np.savez(f"data/processed/profiles_{split}.npz", **data)
    print(f"\n{split}: {data['X'].shape}, anomalous: {int(data['y'].sum())} ({data['y'].mean():.2%})")
