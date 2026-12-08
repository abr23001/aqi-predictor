"""Add the hourly AQI proxy (the forecast target) to the Harris County hourly table.

Run from the project root:   python src/features/target.py
Input:  data/interim/county_48_201_hourly.parquet   (from src/data/build_county.py)
Output: data/interim/county_48_201_aqi.parquet      (same table + target columns)

Target (ROADMAP 1.4, decided 2026-12-06): an "hourly AQI proxy" from trailing averages over
each pollutant's official EPA averaging period, averaged per monitor first, then the county max:
  PM2.5, PM10 -> 24 h     O3 -> 8 h (and the 1-hour table from 0.125 ppm, the higher wins)
  CO -> 8 h               NO2, SO2 -> 1 h
The AQI is the highest sub-index; it's missing when PM2.5 or O3 is missing.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # lets us import aqi.py from this folder
from aqi import category, overall_aqi, sub_index

ROOT = Path(__file__).resolve().parents[2]
INTERIM = ROOT / "data" / "interim"
STATE, COUNTY = 48, 201

# sub-index name -> column in the hourly table that holds its concentration
SOURCES = {"pm25_24h": "pm25_24h", "pm10_24h": "pm10_24h", "o3_8h": "o3_8h", "o3_1h": "o3",
           "co_8h": "co_8h", "so2_1h": "so2", "no2_1h": "no2"}
POLLUTANT_OF = {"pm25_24h": "PM2.5", "pm10_24h": "PM10", "o3": "O3", "co_8h": "CO",
                "so2_1h": "SO2", "no2_1h": "NO2"}


def add_target(table):
    """Sub-indices per pollutant, the overall AQI, its category, and the dominant pollutant."""
    subs = pd.DataFrame({name: sub_index(table[column], name) for name, column in SOURCES.items()})
    # Ozone's index is the higher of the 8-hour and 1-hour ones (1-hour only exists from 0.125 ppm).
    # The 8-hour value is the required one: the 1-hour index alone doesn't count as "O3 present".
    has_o3_8h = subs["o3_8h"].notna()
    subs["o3"] = subs[["o3_8h", "o3_1h"]].max(axis=1).where(has_o3_8h)
    subs = subs.drop(columns=["o3_8h", "o3_1h"])

    out = table.copy()
    for name in subs.columns:
        out[f"aqi_{name}"] = subs[name]
    out["aqi"] = overall_aqi(subs, required=("pm25_24h", "o3"))
    out["aqi_category"] = category(out["aqi"])
    # Dominant pollutant = the highest sub-index. Ties go to the first column (PM2.5, then PM10, ...).
    # Rows where the AQI is missing are skipped (idxmax fails on an all-missing row).
    valid = out["aqi"].notna()
    out["dominant"] = pd.Series(pd.NA, index=out.index, dtype="string")
    out.loc[valid, "dominant"] = subs[valid].idxmax(axis=1).map(POLLUTANT_OF)
    return out


def main():
    table = pd.read_parquet(INTERIM / f"county_{STATE}_{COUNTY}_hourly.parquet")
    out = add_target(table)
    path = INTERIM / f"county_{STATE}_{COUNTY}_aqi.parquet"
    out.to_parquet(path, index=False)

    aqi = out["aqi"]
    print(f"{len(out):,} hours, AQI missing in {aqi.isna().sum()}")
    print(f"AQI mean {aqi.mean():.1f}, std {aqi.std():.1f}, min {aqi.min():.0f}, max {aqi.max():.0f}")
    print("Categories (% of hours):", (out["aqi_category"].value_counts(normalize=True) * 100)
          .round(1).to_dict())
    print("Dominant pollutant (% of hours):", (out["dominant"].value_counts(normalize=True) * 100)
          .round(1).to_dict())
    print(f"Saved {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
