"""
Task 2 helpers: load profile windows, normalize them, score them (protocol section 6).
"""
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

LOG_SCALE_W = 10.0          # same log compression as task 1 (E27)
STEP_MIN = 10               # distance between validation/test windows
MAX_FALSE_PER_DAY = 2.0     # N6b


def load_profiles(split):
    data = np.load(f"data/processed/profiles_{split}.npz")
    return {key: data[key] for key in data.files}


def fit_scale(X):
    return float(np.percentile(np.log1p(np.maximum(X, 0) / LOG_SCALE_W), 99.9))


def normalize(X, scale):
    x = np.log1p(np.maximum(X, 0) / LOG_SCALE_W) / scale      # base load is NOT removed: it is the signal here
    return np.clip(x, 0.0, 1.0).astype(np.float32)[..., np.newaxis]


def strips(d):
    """yield (house, channel, positions) for every virtual strip, positions in time order"""
    for house, channel in sorted(set(zip(d["house"].tolist(), d["channel"].tolist()))):
        yield house, channel, np.flatnonzero((d["house"] == house) & (d["channel"] == channel))


def runs(flag, end):
    """number of uninterrupted runs of True (a gap in time also ends a run)"""
    if not flag.any():
        return 0
    gap = np.diff(end) > np.timedelta64(STEP_MIN, "m")
    start = flag & np.concatenate([[True], ~flag[:-1] | gap])
    return int(start.sum())


def hints(d, score, t):
    """false hints per day (mean and worst strip) and share of anomalies with at least one hint"""
    per_day, found, total = [], 0, 0
    for _, _, i in strips(d):
        flag, y, end = score[i] >= t, d["y"][i] == 1, d["end"][i]
        days = (~y).sum() * STEP_MIN / 1440
        per_day.append(runs(flag & ~y, end) / days)
        gap = np.concatenate([[True], np.diff(end) > np.timedelta64(STEP_MIN, "m")])
        episode = np.cumsum(y & (np.concatenate([[True], ~y[:-1]]) | gap)) * y   # number of the anomaly
        for e in range(1, episode.max() + 1):
            total += 1
            found += bool(flag[episode == e].any())
    return float(np.mean(per_day)), float(np.max(per_day)), found, total


def choose_threshold(d, score):
    """smallest threshold with at most 2 false hints per day on average (finds the most anomalies)"""
    best = float(score.max())
    for t in np.unique(np.quantile(score, np.linspace(0.999, 0.5, 200)))[::-1]:
        if hints(d, score, t)[0] > MAX_FALSE_PER_DAY:
            break
        best = float(t)
    return best


def report(name, d, score):
    y = d["y"]
    row = {"method": name, "pr_auc": average_precision_score(y, score), "roc_auc": roc_auc_score(y, score)}
    for house, channel, i in strips(d):
        if y[i].any():
            row[f"pr_h{house}c{channel}"] = average_precision_score(y[i], score[i])
    return row
