"""Pull every reading for one county out of the 20 raw files into one small Parquet file.

Run from the project root:   python src/data/extract_county.py
Output: data/interim/county_{state}_{county}_raw.parquet, one row per monitor and hour,
untouched values (no cleaning yet). Later steps (build_county.py) read this small file
instead of re-reading 870 MB of zips.
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # lets us import load.py from this folder
from load import ROOT, POLLUTANTS, WEATHER, YEARS, load_hourly

STATE, COUNTY = 48, 201  # Harris County, Texas (Houston); chosen in ROADMAP 1.2

COLUMNS = ["State Code", "County Code", "Site Num", "Parameter Code", "POC",
           "Latitude", "Longitude", "Sample Measurement", "MDL", "Qualifier", "Method Code"]
RENAME = {"Site Num": "site", "Parameter Code": "param", "POC": "poc", "Latitude": "lat",
          "Longitude": "lon", "Sample Measurement": "value", "MDL": "mdl",
          "Qualifier": "qualifier", "Method Code": "method"}


def extract(key, year):
    """Rows of one raw file that belong to the chosen county."""
    df = load_hourly(key, year, COLUMNS)
    df = df[(df["State Code"] == STATE) & (df["County Code"] == COUNTY)]
    return df.drop(columns=["State Code", "County Code"]).rename(columns=RENAME)


def main():
    start = time.time()
    parts = []
    for key in list(POLLUTANTS) + WEATHER:
        for year in YEARS:
            parts.append(extract(key, year))
            print(f"{key} {year}: {len(parts[-1]):,} rows ({time.time() - start:.0f}s)")

    out = pd.concat(parts, ignore_index=True)
    out = out.sort_values(["param", "site", "poc", "hour"]).reset_index(drop=True)
    path = ROOT / "data" / "interim" / f"county_{STATE}_{COUNTY}_raw.parquet"
    out.to_parquet(path, index=False)
    print(f"Saved {len(out):,} rows to {path.relative_to(ROOT)} in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()
