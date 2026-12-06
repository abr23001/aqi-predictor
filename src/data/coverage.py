"""How complete is each monitor and each county? Picks candidate counties for the pilot.

Run from the project root:   python src/data/coverage.py
Reads the 20 raw files one at a time (peak ~8 GB RAM on the biggest, WIND), then works on small outputs.
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # lets us import load.py from this folder
from load import ROOT, POLLUTANTS, WEATHER, WEATHER_PARAMS, YEARS, HOURS_IN_YEAR, load_hourly

INTERIM = ROOT / "data" / "interim"
HOURS_DIR = INTERIM / "county_hours"  # one file per parameter-year: (state, county, hour) rows
TABLES = ROOT / "reports" / "tables"

RENAME = {"State Code": "state", "County Code": "county", "Site Num": "site",
          "Parameter Code": "param", "POC": "poc", "Latitude": "lat", "Longitude": "lon",
          "Sample Measurement": "value", "Units of Measure": "units",
          "State Name": "state_name", "County Name": "county_name"}
MONITOR = ["state", "county", "site", "param", "poc"]  # one physical instrument
COUNTY = ["state", "county"]
POLLUTANT_CODES = [int(k) for k in POLLUTANTS]
# Weather needed for the model. Dew point (62103) is left out: few counties report it.
MODEL_WEATHER = [62101, 62201, 61103, 61104, 64101]


def scan_file(key, year):
    """Read one raw file; save its county-hour sets; return its monitor and units tables."""
    df = load_hourly(key, year, list(RENAME)).rename(columns=RENAME)
    units = df.groupby(["param", "units"]).size().rename("rows").reset_index()

    df = df[df["value"].notna()]  # an hour only counts if it has a measurement
    monitors = df.groupby(MONITOR).agg(
        hours=("hour", "nunique"), first=("hour", "min"), last=("hour", "max"),
        lat=("lat", "first"), lon=("lon", "first"),
        state_name=("state_name", "first"), county_name=("county_name", "first")).reset_index()
    monitors["year"] = year

    # County-hour set: hours where at least one monitor in the county has a reading.
    for param, part in df.groupby("param"):
        hours = part[COUNTY + ["hour"]].drop_duplicates()
        hours = hours.astype({"state": "int8", "county": "int16", "hour": "int32"})
        hours.to_parquet(HOURS_DIR / f"{param}_{year}.parquet", index=False)
    return monitors, units


def county_table(monitors):
    """Per county, parameter and year: hours with any reading, coverage, sites, monitors."""
    parts = []
    for path in sorted(HOURS_DIR.glob("*.parquet")):
        param, year = map(int, path.stem.split("_"))
        n = pd.read_parquet(path).groupby(COUNTY).size().rename("county_hours").reset_index()
        parts.append(n.assign(param=param, year=year))
    counties = pd.concat(parts, ignore_index=True)
    counties["coverage"] = counties["county_hours"] / counties["year"].map(HOURS_IN_YEAR)

    counts = monitors.groupby(COUNTY + ["param", "year"]).agg(
        n_sites=("site", "nunique"), n_monitors=("poc", "size")).reset_index()
    return counties.merge(counts, on=COUNTY + ["param", "year"])


def joint_coverage(keys, params, year):
    """Percent of the year's hours where EVERY parameter in `params` has a county reading."""
    parts = [pd.read_parquet(HOURS_DIR / f"{p}_{year}.parquet").merge(keys) for p in params]
    per_hour = pd.concat(parts).groupby(COUNTY + ["hour"]).size()  # how many params this hour
    full = (per_hour == len(params)).groupby(COUNTY).sum().rename("n").reset_index()
    n = keys.merge(full, on=COUNTY, how="left")["n"].fillna(0)  # keeps the order of `keys`
    return (100 * n / HOURS_IN_YEAR[year]).round(1).to_numpy()


def candidates(counties, monitors):
    """One row per county with all 6 pollutants in both years, with coverage columns."""
    poll = counties[counties["param"].isin(POLLUTANT_CODES)]
    n_combos = poll.groupby(COUNTY).size()  # (pollutant, year) pairs present
    keys = n_combos[n_combos == len(POLLUTANT_CODES) * len(YEARS)].reset_index()[COUNTY]

    names = monitors.groupby(COUNTY)[["state_name", "county_name"]].first().reset_index()
    sites = (monitors[monitors["param"].isin(POLLUTANT_CODES)]
             .groupby(COUNTY)["site"].nunique().rename("n_sites").reset_index())
    out = keys.merge(names, on=COUNTY).merge(sites, on=COUNTY)

    # Coverage per pollutant per year, e.g. column "PM2.5_2023", in percent.
    poll = poll.assign(col=poll["param"].astype(str).map(POLLUTANTS) + "_" + poll["year"].astype(str))
    wide = (100 * poll.pivot_table(index=COUNTY, columns="col", values="coverage")).round(1)
    cov_cols = [f"{name}_{y}" for name in POLLUTANTS.values() for y in YEARS]
    out = out.merge(wide[cov_cols].reset_index(), on=COUNTY)
    out["min_pollutant_coverage"] = out[cov_cols].min(axis=1)

    # Weather coverage, worse of the two years. Grid of every county x param x year, so a
    # missing parameter-year counts as 0 % instead of silently disappearing.
    grid = (out[COUNTY].merge(pd.DataFrame({"param": list(WEATHER_PARAMS)}), how="cross")
            .merge(pd.DataFrame({"year": YEARS}), how="cross")
            .merge(counties, on=COUNTY + ["param", "year"], how="left").fillna({"coverage": 0}))
    worst = (100 * grid.groupby(COUNTY + ["param"])["coverage"].min()).round(1).unstack()
    worst.columns = [f"{WEATHER_PARAMS[c]}_min" for c in worst.columns]
    out = out.merge(worst.reset_index(), on=COUNTY)

    keys = out[COUNTY]  # same row order as `out`
    for y in YEARS:
        out[f"joint_all6_{y}"] = joint_coverage(keys, POLLUTANT_CODES, y)
    out["joint_all6_min"] = out[[f"joint_all6_{y}" for y in YEARS]].min(axis=1)
    both = [joint_coverage(keys, POLLUTANT_CODES + MODEL_WEATHER, y) for y in YEARS]
    out["joint_all6_plus_weather_min"] = pd.DataFrame(both).min(axis=0).to_numpy()
    return out.sort_values(["joint_all6_plus_weather_min", "joint_all6_min"], ascending=False)


def thresholds(cands):
    """How many candidate counties pass each coverage floor."""
    floors = [75, 85, 90, 95]
    cols = ["min_pollutant_coverage", "joint_all6_min", "joint_all6_plus_weather_min"]
    return pd.DataFrame({"floor_pct": floors} |
                        {c: [(cands[c] >= f).sum() for f in floors] for c in cols})


def main():
    """Scan all raw files, then build the county tables."""
    start = time.time()
    HOURS_DIR.mkdir(parents=True, exist_ok=True)
    monitors, units = [], []
    for key in list(POLLUTANTS) + WEATHER:
        for year in YEARS:
            m, u = scan_file(key, year)
            monitors.append(m)
            units.append(u)
            print(f"{key} {year}: params {sorted(m['param'].unique().tolist())}, {len(m)} monitors "
                  f"({time.time() - start:.0f}s)")
            del m, u

    monitors = pd.concat(monitors, ignore_index=True)
    for col in ["first", "last"]:  # hours since epoch -> readable GMT timestamps
        monitors[col] = pd.to_datetime(monitors[col], unit="h")
    monitors.to_parquet(INTERIM / "coverage_monitor.parquet", index=False)

    units = pd.concat(units).groupby(["param", "units"])["rows"].sum().reset_index()
    units.to_csv(TABLES / "units.csv", index=False)
    multi = units.groupby("param").size()
    print("Parameters with more than one unit:", list(multi[multi > 1].index) or "none")
    known = set(POLLUTANT_CODES) | set(WEATHER_PARAMS)
    print("Unexpected parameter codes:", sorted(set(units["param"]) - known) or "none")

    counties = county_table(monitors)
    counties.to_parquet(INTERIM / "coverage_county.parquet", index=False)
    cands = candidates(counties, monitors)
    cands.to_csv(TABLES / "county_candidates.csv", index=False)
    table = thresholds(cands)
    table.to_csv(TABLES / "county_thresholds.csv", index=False)

    print(f"\n{len(cands)} counties have all 6 pollutants in both years.\n")
    print(table.to_string(index=False))
    show = ["state", "county", "state_name", "county_name", "n_sites", "min_pollutant_coverage",
            "joint_all6_min", "joint_all6_plus_weather_min"]
    print("\nTop 15 candidates:\n" + cands[show].head(15).to_string(index=False))
    print(f"\nDone in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()
