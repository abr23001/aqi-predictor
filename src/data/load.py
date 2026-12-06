"""Load one EPA AirData hourly file (data/raw/hourly_{key}_{year}.zip) into pandas."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # project root: src/data/load.py -> up 2 folders
RAW = ROOT / "data" / "raw"

# File keys. Pollutant files hold one parameter; the key is its parameter code.
POLLUTANTS = {"88101": "PM2.5", "81102": "PM10", "44201": "O3",
              "42602": "NO2", "42401": "SO2", "42101": "CO"}
# Weather files can hold several parameters (e.g. RH_DP = humidity + dew point).
WEATHER = ["TEMP", "RH_DP", "WIND", "PRESS"]
WEATHER_PARAMS = {62101: "temp", 62201: "rh", 62103: "dew_point",
                  61103: "wind_speed", 61104: "wind_dir", 64101: "pressure"}
YEARS = [2023, 2024]
HOURS_IN_YEAR = {2023: 8760, 2024: 8784}  # 2024 is a leap year: 366 * 24

# Read these as text. With engine="pyarrow", dates would otherwise become datetime.date objects.
TEXT_COLUMNS = ["Date GMT", "Time GMT", "Units of Measure", "State Name", "County Name",
                "Qualifier"]  # Qualifier mixes numbers ("2") and codes ("IT"): keep it text
# EPA advisory (26 Aug 2024): PM2.5 methods 236/238 are uncorrected duplicates of 636/638.
PM25_DROP_METHODS = [236, 238]


def load_hourly(key, year, columns):
    """Read selected columns of one hourly file and add an integer GMT `hour` column."""
    cols = list(dict.fromkeys(list(columns) + ["Date GMT", "Time GMT"]))  # always need GMT time
    if key == "88101" and "Method Code" not in cols:
        cols.append("Method Code")
    text = {c: "string" for c in TEXT_COLUMNS if c in cols}
    df = pd.read_csv(RAW / f"hourly_{key}_{year}.zip", usecols=cols, dtype=text, engine="pyarrow")

    if key == "88101":
        df = df[~df["Method Code"].isin(PM25_DROP_METHODS)]

    # Hours since 1970-01-01 00:00 GMT, as int64. GMT avoids time-zone and daylight-saving issues.
    stamp = pd.to_datetime(df["Date GMT"] + " " + df["Time GMT"], format="%Y-%m-%d %H:%M")
    df["hour"] = ((stamp - pd.Timestamp("1970-01-01")) // pd.Timedelta(hours=1)).astype("int64")
    return df.drop(columns=[c for c in ["Date GMT", "Time GMT"] if c not in columns])
