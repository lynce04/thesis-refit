import pandas as pd
import matplotlib.pyplot as plt 

house = 2 
channel = 8
grid_s = 8
max_fill_s = 120

on_threshold = {
    "high_load": 200,
    "motor_load": 30,
    "continuous_load": 15,
}

event_num = 100
minutes_around = 30

table = pd.read_csv("data/processed/channel_map.csv")
row = table[ (table["house_number"]== house) & (table["channel_num"]==channel)& (table["load_type"]!= "excluded")]
load_type = row["load_type"].iloc[0]
threshold = on_threshold[load_type]

df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
df = df.set_index("Time")
grid = df[f"Appliance{channel}"].resample(f"{grid_s}s").last()
filled = grid.ffill(limit= max_fill_s//grid_s) 


is_on = filled >= threshold
is_on = is_on.astype(int)
stateChange = is_on.diff()
valid = filled.notna() & filled.shift(1).notna()
on_times = stateChange.index[(stateChange ==1 ) & valid]
off_times = stateChange.index[(stateChange == -1)& valid]

print(f"load type: {load_type}, on-threshold: {threshold} W")
print(f"ON events: {len(on_times)}\nOFF events: {len(off_times)}")

centre = on_times[event_num]
span = pd.Timedelta(minutes=minutes_around)
start = centre - span
end = centre + span
window = filled[start:end]

on_in_window = on_times[(on_times >= start) & (on_times <= end)]
off_in_window = off_times[(off_times >= start) & (off_times <= end)]

plt.figure(figsize=(12, 5))
plt.plot(window.index, window.to_numpy(), label="power")
plt.scatter(on_in_window, window[on_in_window], color="green", label="ON")
plt.scatter(off_in_window, window[off_in_window], color="red", label="OFF")
plt.axhline(threshold, color="gray", linestyle="--", label="on-threshold")
plt.title(f"House {house}, channel {channel}, around {centre}")
plt.xlabel("time")
plt.ylabel("power [W]")
plt.legend()
plt.savefig(f"reports/figures/event_house{house}_channel{channel}_states.png", dpi=150)
plt.show()


