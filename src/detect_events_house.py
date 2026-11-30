import pandas as pd

grid_s = 8
max_fill_s = 120
on_threshold_w = {
    "high_load": 500,
    "motor_load": 30,
    "continuous_load": 15,
}


def detect_events(filled, threshold):
    is_on = (filled >= threshold).astype(int)
    state_change = is_on.diff()
    valid = filled.notna() & filled.shift(1).notna()
    on_times = state_change.index[(state_change == 1) & valid]
    off_times = state_change.index[(state_change == -1) & valid]
    return on_times, off_times


channel_map = pd.read_csv("data/processed/channel_map.csv")
relevant = channel_map[channel_map["load_type"] != "excluded"]
houses = sorted(relevant["house_number"].unique())

rows = []
for house in houses:
    print(f"House {house} ...")
    channels = relevant[relevant["house_number"] == house]

    df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
    df = df.set_index("Time")

    for _, row in channels.iterrows():
        channel = row["channel_num"]
        load_type = row["load_type"]
        threshold = on_threshold_w[load_type]

        grid = df[f"Appliance{channel}"].resample(f"{grid_s}s").last()
        filled = grid.ffill(limit=max_fill_s // grid_s)

        on_times, off_times = detect_events(filled, threshold)

        rows.append({
            "house": house,
            "channel": channel,
            "name": row["name"],
            "load_type": load_type,
            "threshold_w": threshold,
            "on_events": len(on_times),
            "off_events": len(off_times),
        })

result = pd.DataFrame(rows)
result.to_csv("data/processed/event_counts.csv", index=False)

print(result.to_string())
print(result.groupby("load_type")[["on_events", "off_events"]].sum())