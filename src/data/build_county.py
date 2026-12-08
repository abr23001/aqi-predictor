"""Build the Harris County hourly table: one row per GMT hour, one column per variable.

Run from the project root:   python src/data/build_county.py
Input:  data/interim/county_48_201_raw.parquet     (from extract_county.py)
Output: data/interim/county_48_201_hourly.parquet

Rules (ROADMAP 1.3, decided 2026-12-06 after validation; reasons in reports/working-report.md 3.7):
  1. Pollutants: county value = MAX across monitors (EPA's county convention).
  2. PM10 from site 1039 only (site 46 is a non-standard monitor that stops mid-2024);
     the table starts when site 1039's PM10 starts (16 Mar 2023).
  3. Per monitor, BEFORE combining: stuck sensors -> missing; one-hour spikes -> missing;
     gaps of <= 3 h -> linear interpolation. Then the same 3 h fill on the county series.
  4. Negative readings stay (EPA: valid data). Only PM2.5 below -MDL -> missing.
     Clipping to 0 happens later, inside the AQI function.
  5. Weather: mean across stations; wind direction averaged as sin/cos (359 and 1 are neighbours).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INTERIM = ROOT / "data" / "interim"
STATE, COUNTY = 48, 201
UTC_OFFSET = -6  # Houston, Central Standard Time (EPA local time never shifts for daylight saving)

POLLUTANTS = {88101: "pm25", 81102: "pm10", 44201: "o3", 42602: "no2", 42401: "so2", 42101: "co"}
WEATHER = {62101: "temp", 62201: "rh", 61103: "wind_speed", 64101: "pressure"}
WIND_DIR = 61104
PM10_SITE = 1039
# AQI averaging periods (EPA): (column, trailing window in hours, minimum valid hours).
# NO2 and SO2 use 1-hour values, which are the hourly columns themselves.
AVERAGING = {88101: ("pm25_24h", 24, 18), 81102: ("pm10_24h", 24, 18),
             44201: ("o3_8h", 8, 6), 42101: ("co_8h", 8, 6)}

MAX_FILL = 3                                    # hours
STUCK = {"pollutant": 48, "weather": 24}        # same exact value this many hours in a row = stuck
SPIKE_RATIO = 3
# Spikes only count from the "Unhealthy for Sensitive Groups" level up (lower AQI 101 breakpoints).
SPIKE_FLOOR = {88101: 35.5, 81102: 155, 44201: 0.071, 42602: 101, 42401: 76, 42101: 9.5}


def fill_short_gaps(s, max_gap=MAX_FILL):
    """Linear-interpolate runs of <= max_gap missing hours that have a value on both sides."""
    missing = s.isna()
    run_len = missing.groupby((missing != missing.shift()).cumsum()).transform("size")
    inside = s.ffill().notna() & s.bfill().notna()
    short = missing & (run_len <= max_gap) & inside
    return s.where(~short, s.interpolate())


def drop_stuck(s, min_run, keep_zeros):
    """Set runs of the exact same value lasting >= min_run hours to missing."""
    run_len = s.groupby((s != s.shift()).cumsum()).transform("size")
    stuck = s.notna() & (run_len >= min_run)
    if keep_zeros:  # long runs of 0 near the detection limit are believable for gases
        stuck &= s != 0
    return s.mask(stuck)


def find_spikes(wide, floor):
    """One-hour spikes: >= floor, > 3x the 2nd-highest monitor AND > 3x its own neighbouring hours."""
    values = np.sort(np.nan_to_num(wide.to_numpy(), nan=-np.inf), axis=1)
    second = pd.Series(values[:, -2] if wide.shape[1] > 1 else np.nan, index=wide.index)
    second = second.where(wide.count(axis=1) >= 2)  # needs at least two monitors that hour
    neighbours = np.fmax(wide.shift(1), wide.shift(-1))  # fmax ignores a missing neighbour
    return (wide >= floor) & wide.gt(SPIKE_RATIO * second, axis=0) & (wide > SPIKE_RATIO * neighbours)


def monitor_table(raw, param, hours):
    """Hour x monitor table for one parameter (columns = (site, poc)) on the full hourly index."""
    part = raw[raw["param"] == param]
    return part.pivot(index="hour", columns=["site", "poc"], values="value").reindex(hours)


def county_pollutant(raw, param, hours, log):
    """Clean each monitor, fill its short gaps, then take the max across monitors.

    Returns the hourly county series and the cleaned (not yet filled) per-monitor table,
    which the rolling averages for the AQI target are computed from.
    """
    wide = monitor_table(raw, param, hours)
    before = wide.count().sum()
    wide = wide.apply(drop_stuck, min_run=STUCK["pollutant"], keep_zeros=True)
    stuck = before - wide.count().sum()
    spikes = find_spikes(wide, SPIKE_FLOOR[param])
    cleaned = wide.mask(spikes)
    log.append((POLLUTANTS[param], wide.shape[1], stuck, int(spikes.to_numpy().sum())))
    return fill_short_gaps(cleaned.apply(fill_short_gaps).max(axis=1)), cleaned


def county_rolling_max(cleaned, hours, min_hours):
    """EPA order ("max of means"): average EACH monitor over the trailing window, then take the max.

    A monitor's average counts only if it has >= min_hours valid readings in the window
    (EPA's 75 % rule: 18 of 24 h for PM, 6 of 8 h for O3 and CO). Uses raw cleaned values,
    not the interpolated ones, like EPA.
    """
    return cleaned.rolling(hours, min_periods=min_hours).mean().max(axis=1)


def county_weather(raw, param, hours, log):
    """Clean each station, fill its short gaps, then average across stations."""
    wide = monitor_table(raw, param, hours)
    before = wide.count().sum()
    wide = wide.apply(drop_stuck, min_run=STUCK["weather"], keep_zeros=False)
    log.append((WEATHER[param], wide.shape[1], before - wide.count().sum(), 0))
    return fill_short_gaps(wide.apply(fill_short_gaps).mean(axis=1))


def county_wind_direction(raw, hours):
    """Average wind direction as a vector: mean of sin and cos across stations, then the angle."""
    wide = monitor_table(raw, WIND_DIR, hours).apply(drop_stuck, min_run=STUCK["weather"], keep_zeros=False)
    rad = np.deg2rad(wide)
    sin = fill_short_gaps(np.sin(rad).apply(fill_short_gaps).mean(axis=1))
    cos = fill_short_gaps(np.cos(rad).apply(fill_short_gaps).mean(axis=1))
    length = np.hypot(sin, cos)
    return sin / length, cos / length, np.rad2deg(np.arctan2(sin, cos)) % 360


def main():
    raw = pd.read_parquet(INTERIM / f"county_{STATE}_{COUNTY}_raw.parquet")

    # Decision 4: PM2.5 below -MDL is invalid. Decision 2: PM10 from site 1039 only.
    bad_pm25 = (raw["param"] == 88101) & (raw["value"] < -raw["mdl"])
    other_pm10 = (raw["param"] == 81102) & (raw["site"] != PM10_SITE)
    print(f"Removed: {bad_pm25.sum()} PM2.5 readings below -MDL, "
          f"{other_pm10.sum()} PM10 readings from sites other than {PM10_SITE}")
    raw = raw[~bad_pm25 & ~other_pm10]

    start = raw.loc[raw["param"] == 81102, "hour"].min()  # first hour of site 1039 PM10
    hours = pd.RangeIndex(start, raw["hour"].max() + 1, name="hour")

    log = []
    table = pd.DataFrame(index=hours)
    for param, name in POLLUTANTS.items():
        table[name], cleaned = county_pollutant(raw, param, hours, log)
        if param in AVERAGING:  # averaged concentrations for the AQI target (ROADMAP 1.4)
            column, window, min_hours = AVERAGING[param]
            table[column] = county_rolling_max(cleaned, window, min_hours)
    for param, name in WEATHER.items():
        table[name] = county_weather(raw, param, hours, log)
    table["wind_sin"], table["wind_cos"], table["wind_dir"] = county_wind_direction(raw, hours)

    averaged = [column for column, _, _ in AVERAGING.values()]
    variables = [c for c in table.columns if c not in averaged]  # hourly model inputs
    table["complete"] = table[variables].notna().all(axis=1)
    table.insert(0, "time_gmt", pd.to_datetime(table.index, unit="h"))
    table.insert(1, "time_local", table["time_gmt"] + pd.Timedelta(hours=UTC_OFFSET))
    out = INTERIM / f"county_{STATE}_{COUNTY}_hourly.parquet"
    table.reset_index().to_parquet(out, index=False)

    print("\nvariable    monitors  stuck-removed  spikes-removed")
    for name, n, stuck, spikes in log:
        print(f"{name:11s} {n:8d} {stuck:14d} {spikes:15d}")
    print(f"\n{len(table):,} hours: {table['time_gmt'].iloc[0]} -> {table['time_gmt'].iloc[-1]} GMT")
    print("Still missing after filling (hours):", table[variables].isna().sum()[lambda s: s > 0].to_dict())
    windows = table["complete"].astype(int).rolling(72).sum().eq(72).sum()
    print(f"Complete hours {table['complete'].mean():.1%}; complete 72-hour windows {windows:,}")
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
