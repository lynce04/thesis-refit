import pandas as pd
import matplotlib.pyplot as plt

house = 2
channel = 8
grid_s = 8
max_fill_s = 120
event_threshold_w = 30
event_number = 100
minutes_around = 30

df = pd.read_csv(f"data/raw/CLEAN_REFIT_081116/CLEAN_House{house}.csv", parse_dates=["Time"])
df = df.set_index("Time")

grid = df[f"Appliance{channel}"].resample(f"{grid_s}s").last()
filled = grid.ffill(limit=max_fill_s // grid_s)
delta_p = filled.diff()

on_times = delta_p.index[delta_p >= event_threshold_w]
off_times = delta_p.index[delta_p <= -event_threshold_w]

centre = on_times[event_number]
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
plt.title(f"House {house}, channel {channel}, around {centre}")
plt.xlabel("time")
plt.ylabel("power [W]")
plt.legend()
plt.savefig(f"reports/figures/event_house{house}_channel{channel}.png", dpi=150)
plt.show()