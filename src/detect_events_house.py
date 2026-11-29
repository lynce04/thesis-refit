import pandas as pd

house = 2 
grid_s = 8
max_fill_s = 120

on_threshold = {
    "high_load": 500,
    "motor_load": 30,
    "continuous_load": 15,
}

def detect_events(filled, threshold):
   is_on = filled >= threshold
   is_on = is_on.astype(int)
   stateChange = is_on.diff()
   valid = filled.notna() & filled.shift(1).notna()
   on_times = stateChange.index[(stateChange ==1 ) & valid]
   off_times = stateChange.index[(stateChange ==-1)& valid]
   return on_times,off_times

table = pd.read_csv("data/processed/channel_map.csv")
channels= table[(table["house_number"] == house) & (table["load_type"] != "excluded")]

df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
df = df.set_index("Time")

rows = []
for _ , row in channels.iterrows():
    channel = row["channel_num"]
    load_type = row["load_type"]
    threshold = on_threshold[load_type]

    grid = df[f"Appliance{channel}"].resample(f"{grid_s}s").last()
    filled = grid.ffill(limit= max_fill_s//grid_s) 

    on_times, off_times = detect_events(filled, threshold)

    rows.append({
        "channel": channel,
        "name": row["name"],
        "load_type": load_type,
        "threshold_w": threshold,
        "on_events": len(on_times),
        "off_events": len(off_times),
    })

result = pd.DataFrame(rows)

print(result)
print(result.groupby("load_type")[["on_events" , "off_events"]].sum())


