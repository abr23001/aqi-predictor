"""Turn the Harris hourly table into model examples: 48 hours in -> the next 24 hours of AQI out.

Run from the project root:   python src/features/windows.py
Input:  data/interim/county_48_201_aqi.parquet     (from src/features/target.py)
Output: data/processed/windows.npz with
    X        (n, 48, 25) float32   inputs for hours t-47 ... t   (oldest first)
    y        (n, 24)     float32   AQI at hours t+1 ... t+24     (column h-1 = horizon h)
    split    (n,)        "train" / "val" / "test"
    origin   (n,)        local time of hour t (the moment the forecast is made)
    features (25,)       column names of X, in order

An example is kept only if all 48 input hours and all 24 target hours are present,
and the whole 72-hour stretch lies inside one split (so no hour is shared across splits).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STATE, COUNTY = 48, 201
N_IN, N_OUT = 48, 24

# Split by LOCAL date, whole quarters (decided 2026-12-07). Inclusive on both ends.
SPLITS = {"train": ("2023-03-16", "2024-06-30"),
          "val": ("2024-07-01", "2024-09-30"),
          "test": ("2024-10-01", "2024-12-31")}

HOURLY = ["pm25", "pm10", "o3", "no2", "so2", "co",
          "temp", "rh", "wind_speed", "pressure", "wind_sin", "wind_cos"]
CALENDAR = ["hour_sin", "hour_cos", "dow_sin", "dow_cos", "doy_sin", "doy_cos"]
PAST_AQI = ["aqi", "aqi_pm25_24h", "aqi_pm10_24h", "aqi_o3", "aqi_co_8h", "aqi_so2_1h", "aqi_no2_1h"]
FEATURES = HOURLY + CALENDAR + PAST_AQI
TARGET = "aqi"


def add_calendar(table):
    """Hour of day, day of week, day of year as sin/cos pairs, from LOCAL time.

    sin/cos puts the cycle on a circle, so 23:00 and 00:00 (or 31 Dec and 1 Jan) end up close together.
    """
    t = table["time_local"]
    cycles = {"hour": (t.dt.hour, 24), "dow": (t.dt.day_of_week, 7), "doy": (t.dt.day_of_year - 1, 365.25)}
    for name, (value, period) in cycles.items():
        angle = 2 * np.pi * value / period
        table[f"{name}_sin"], table[f"{name}_cos"] = np.sin(angle), np.cos(angle)
    return table


def label_splits(table):
    """'train' / 'val' / 'test' for each hour, from its local date (None outside all splits)."""
    date = table["time_local"].dt.normalize()
    label = pd.Series(None, index=table.index, dtype="object")
    for name, (first, last) in SPLITS.items():
        label[(date >= first) & (date <= last)] = name
    return label


def make_windows(table):
    """All valid (inputs, targets) pairs, sliding one hour at a time."""
    inputs = table[FEATURES].to_numpy(np.float32)
    target = table[TARGET].to_numpy(np.float32)
    split = label_splits(table).to_numpy()
    usable = ~np.isnan(inputs).any(axis=1)  # an hour can be an input only if every feature is present

    X, y, labels, origins = [], [], [], []
    for t in range(N_IN - 1, len(table) - N_OUT):
        hours_in = slice(t - N_IN + 1, t + 1)       # t-47 ... t
        hours_out = slice(t + 1, t + N_OUT + 1)      # t+1 ... t+24
        stretch = split[t - N_IN + 1: t + N_OUT + 1]
        if (usable[hours_in].all() and not np.isnan(target[hours_out]).any()
                and stretch[0] is not None and (stretch == stretch[0]).all()):
            X.append(inputs[hours_in])
            y.append(target[hours_out])
            labels.append(stretch[0])
            origins.append(table["time_local"].iloc[t])
    return np.stack(X), np.stack(y), np.array(labels), np.array(origins, dtype="datetime64[h]")


def main():
    table = pd.read_parquet(ROOT / "data" / "interim" / f"county_{STATE}_{COUNTY}_aqi.parquet")
    table = add_calendar(table)
    X, y, split, origin = make_windows(table)

    out = ROOT / "data" / "processed" / "windows.npz"
    np.savez_compressed(out, X=X, y=y, split=split, origin=origin, features=np.array(FEATURES))
    print(f"X {X.shape}, y {y.shape}  ({X.nbytes / 1e6:.0f} MB)")
    for name in SPLITS:
        mask = split == name
        print(f"  {name:5s} {mask.sum():6,} windows  {origin[mask].min()} -> {origin[mask].max()}  "
              f"target mean {y[mask].mean():.1f}")
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
