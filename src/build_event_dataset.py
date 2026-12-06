import numpy as np
import pandas as pd

from event_utils import ON_THRESHOLD_W, detect_events, to_grid

points_before = 6
points_after = 2
window_length = points_before + 1 + points_after

channel_map = pd.read_csv("data/processed/channel_map.csv")
relevant = channel_map[channel_map["load_type"] != "excluded"]
houses = sorted(relevant["house_number"].unique())

windows = []
labels = []
metadata = []

for house in houses:
    print(f"House {house} ...")
    channels = relevant[relevant["house_number"] == house]

    df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
    df = df.set_index("Time")
    aggregate_filled = to_grid(df["Aggregate"])

    for _, row in channels.iterrows():
        channel = row["channel_num"]
        load_type = row["load_type"]
        threshold = ON_THRESHOLD_W[load_type]

        appliance_filled = to_grid(df[f"Appliance{channel}"])
        on_times, off_times = detect_events(appliance_filled, threshold)

        for times, direction in [(on_times, "on"), (off_times, "off")]:
            for event_time in times:
                position = aggregate_filled.index.get_loc(event_time)
                if not isinstance(position, int):
                    continue
                window = aggregate_filled.iloc[position - points_before : position + points_after + 1]

                if len(window) != window_length or window.isna().any():
                    continue

                windows.append(window.to_numpy())
                labels.append(f"{load_type}_{direction}")
                metadata.append({"house": house, "channel": channel, "time": event_time})

X = np.array(windows)
y = np.array(labels)
np.savez("data/processed/events_dataset.npz", X=X, y=y)
pd.DataFrame(metadata).to_csv("data/processed/events_metadata.csv", index=False)

print(X.shape)
print(pd.Series(y).value_counts())