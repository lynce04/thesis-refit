"""
Measure how often the Shelly updates its apower value (E8).
Usage: python -m src.measurement.measure_shelly_rate <shelly_ip> [duration_s] [output_name]
"""

import sys
import time

import pandas as pd
import requests

ip = sys.argv[1]
duration_s = int(sys.argv[2]) if len(sys.argv) > 2 else 300
output_name = sys.argv[3] if len(sys.argv) > 3 else "shelly_rate_test"
url = f"http://{ip}/rpc/Switch.GetStatus?id=0"

csv_path = f"data/raw/{output_name}.csv"
with open(csv_path, "w") as f:
    f.write("t,apower\n")  # header line

failed = 0
start = time.time()
while time.time() - start < duration_s:
    t = time.time()
    try:
        status = requests.get(url, timeout=2).json()
        with open(csv_path, "a") as f:
            f.write(f"{t},{status['apower']}\n")  # save each value immediately
    except requests.RequestException:
        failed += 1  # no answer in time: skip this second
    time.sleep(max(0.0, 1.0 - (time.time() - t)))  # keep a 1 s rhythm

df = pd.read_csv(csv_path)

changes = df[df["apower"].diff() != 0]
intervals = changes["t"].diff().dropna()
print(f"Samples: {len(df)}, value changes: {len(changes)}")
print("Time between value changes (s):")
print(intervals.describe().round(2))
print(f"Failed requests: {failed}")
