"""
Inspect where the largest aggregate jump lies relative to the appliance event.

For every appliance event (from the appliance channel), look at the aggregate
delta within +/- max_offset grid points and record where the largest jump in
the matching direction occurs. Events without any jump in the matching
direction are counted as "none".
"""

import numpy as np
import pandas as pd

from src.common.event_utils import ON_THRESHOLD_W, detect_events, to_grid

max_offset = 3

channel_map = pd.read_csv("data/processed/channel_map.csv")
relevant = channel_map[channel_map["load_type"] != "excluded"]
houses = sorted(relevant["house_number"].unique())

rows = []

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
            for event_time in times:
                position = aggregate_filled.index.get_loc(event_time)
                if not isinstance(position, (int, np.integer)):
                    continue  # duplicate timestamps -> skip

                if position - max_offset < 0:
                    continue  # window would start before the data

                around = delta_p.iloc[position - max_offset : position + max_offset + 1]
                if len(around) != 2 * max_offset + 1 or around.isna().any():
                    continue  # window at the end of the data or contains a gap

                values = around.to_numpy()
                if direction == "on":
                    best = np.argmax(values)
                    found = values[best] > 0  # any rise at all in the window?
                else:
                    best = np.argmin(values)
                    found = values[best] < 0  # any drop at all in the window?

                offset = str(best - max_offset) if found else "none"

                rows.append({
                    "load_type": load_type,
                    "direction": direction,
                    "offset": offset,
                    "jump_w": values[best],
                })

result = pd.DataFrame(rows)
result["label"] = result["load_type"] + "_" + result["direction"]

offset_order = [str(i) for i in range(-max_offset, max_offset + 1)] + ["none"]

counts = (
    pd.crosstab(result["label"], result["offset"])
    .reindex(columns=offset_order, fill_value=0)
)
shares = (counts.div(counts.sum(axis=1), axis=0) * 100).round(1)
median_jump = (
    result.pivot_table(index="label", columns="offset", values="jump_w", aggfunc="median")
    .reindex(columns=offset_order)
    .round(0)
)

print("\nEvent counts per offset:")
print(counts)
print("\nShare per offset (%):")
print(shares)
print("\nMedian jump (W) per offset:")
print(median_jump)