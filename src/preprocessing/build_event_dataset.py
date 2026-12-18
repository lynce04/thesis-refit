"""
Build the event dataset: one window of the aggregate per appliance event.

The appliance channel provides the label and the search area. The window is
anchored at the largest aggregate jump in the matching direction within
+/- ANCHOR_TOLERANCE grid points (E18), as the ESP32 will do in operation.
Shared anchors: keep one window if all labels agree, drop all if they differ (E19).
Usage: python -m src.preprocessing.build_event_dataset
"""

from collections import Counter
import sys
import numpy as np
import pandas as pd

from src.common.event_utils import ANCHOR_TOLERANCE, ON_THRESHOLD_W, detect_events, find_anchor, to_grid

points_before = 6
points_after = int(sys.argv[1]) if len(sys.argv) > 1 else 2   # E12: optional argument
window_length = points_before + 1 + points_after
suffix = "" if points_after == 2 else f"_after{points_after}"  # main dataset keeps its name

channel_map = pd.read_csv("data/processed/channel_map.csv")
relevant = channel_map[channel_map["load_type"] != "excluded"]
houses = sorted(relevant["house_number"].unique())

windows = []
labels = []
metadata = []
dropped = Counter()  # counts dropped events per (label, reason)

for house in houses:
    print(f"House {house} ...")
    channels = relevant[relevant["house_number"] == house]

    df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
    df = df.set_index("Time")
    aggregate_filled = to_grid(df["Aggregate"])
    delta_p = aggregate_filled.diff()  # delta_p[i] = P[i] - P[i-1]

    for _, row in channels.iterrows():
        channel = row["channel_num"]
        load_type = row["load_type"]
        threshold = ON_THRESHOLD_W[load_type]

        appliance_filled = to_grid(df[f"Appliance{channel}"])
        on_times, off_times = detect_events(appliance_filled, threshold)

        for times, direction in [(on_times, "on"), (off_times, "off")]:
            label = f"{load_type}_{direction}"

            for event_time in times:
                position = aggregate_filled.index.get_loc(event_time)
                if not isinstance(position, (int, np.integer)):
                    dropped[(label, "duplicate_time")] += 1
                    continue

                anchor = find_anchor(delta_p, position, direction)
                if anchor is None:
                    dropped[(label, "no_anchor")] += 1
                    continue

                window = aggregate_filled.iloc[anchor - points_before : anchor + points_after + 1]
                if anchor - points_before < 0 or len(window) != window_length or window.isna().any():
                    dropped[(label, "invalid_window")] += 1
                    continue

                windows.append(window.to_numpy())
                labels.append(label)
                metadata.append({
                    "house": house,
                    "channel": channel,
                    "event_time": event_time,
                    "anchor_time": aggregate_filled.index[anchor],
                    "offset": anchor - position,
                    "jump_w": delta_p.iloc[anchor],  # aggregate jump at the anchor
                })

X = np.array(windows)
y = np.array(labels)
meta = pd.DataFrame(metadata)
meta["label"] = y

# Shared anchors: keep one window if all labels agree, drop all if they differ
n_labels = meta.groupby(["house", "anchor_time"])["label"].transform("nunique")
is_first = ~meta.duplicated(subset=["house", "anchor_time"], keep="first")
keep = ((n_labels == 1) & is_first).to_numpy()

print(f"\nRemoved as duplicate (same label): {((n_labels == 1) & ~is_first).sum()}")
print(f"Removed as ambiguous (different labels): {(n_labels > 1).sum()}")

X = X[keep]
y = y[keep]
meta = meta[keep].reset_index(drop=True)

np.savez(f"data/processed/events_dataset{suffix}.npz", X=X, y=y)
meta.to_csv(f"data/processed/events_metadata{suffix}.csv", index=False)

print(f"\nAnchor tolerance: +/- {ANCHOR_TOLERANCE} grid points")
print(X.shape)
print("\nWindows per class:")
print(meta["label"].value_counts())

print("\nDropped events per class and reason:")
print(pd.Series(dropped).unstack(fill_value=0))

print("\nOffset distribution per class (%):")
print((pd.crosstab(meta["label"], meta["offset"], normalize="index") * 100).round(1))

print("\nAnchor jump size per class (absolute W):")
abs_jump = meta["jump_w"].abs()
print(abs_jump.groupby(meta["label"]).describe(percentiles=[0.1, 0.25, 0.5]).round(0))

shared = meta.duplicated(subset=["house", "anchor_time"], keep=False).sum()
print(f"\nWindows sharing an anchor after cleaning (should be 0): {shared}")