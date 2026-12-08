"""EPA AQI: concentration -> sub-index per pollutant, then the overall AQI (max over pollutants).

Follows reports/aqi-reference.md (EPA Technical Assistance Document, 2024 breakpoints;
identical in the May 2026 edition). For each pollutant:
  1. clip negatives to 0      (EPA keeps negative readings as data; an index can't be negative)
  2. truncate                 (O3 3 decimals; PM2.5, CO 1 decimal; PM10, SO2, NO2 integers)
  3. find the breakpoint row that contains the value
  4. Equation 1: I = (I_hi - I_lo) / (C_hi - C_lo) * (C - C_lo) + I_lo
  5. round half up            (EPA's own example: 125.5 -> 126)
Works on single numbers, numpy arrays, and pandas Series. Missing (NaN) in -> NaN out.
"""
import numpy as np
import pandas as pd

# Rows: (C_lo, C_hi, I_lo, I_hi). The last row of each table runs to the "AQI = 500"
# concentration (TAD footnote 4) and is extended past it for higher values (eCFR 3.4c).
BREAKPOINTS = {
    "pm25_24h": [(0.0, 9.0, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150),
                 (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)],
    "pm10_24h": [(0, 54, 0, 50), (55, 154, 51, 100), (155, 254, 101, 150),
                 (255, 354, 151, 200), (355, 424, 201, 300), (425, 604, 301, 500)],
    # 8-hour O3 has no rows above 0.200 ppm (AQI > 300 comes from 1-hour O3); the last row is extended.
    "o3_8h": [(0.000, 0.054, 0, 50), (0.055, 0.070, 51, 100), (0.071, 0.085, 101, 150),
              (0.086, 0.105, 151, 200), (0.106, 0.200, 201, 300)],
    # 1-hour O3 starts at 0.125 ppm: lower values are "disregarded" (blank cells in the table).
    "o3_1h": [(0.125, 0.164, 101, 150), (0.165, 0.204, 151, 200), (0.205, 0.404, 201, 300),
              (0.405, 0.604, 301, 500)],
    "co_8h": [(0.0, 4.4, 0, 50), (4.5, 9.4, 51, 100), (9.5, 12.4, 101, 150),
              (12.5, 15.4, 151, 200), (15.5, 30.4, 201, 300), (30.5, 50.4, 301, 500)],
    # 1-hour SO2 only defines AQI up to 200; above that EPA uses 24-hour SO2 (not implemented:
    # Harris never comes close, max 26.8 ppb). Values >= 305 ppb are capped at 200 (TAD p. 16 edge case).
    "so2_1h": [(0, 35, 0, 50), (36, 75, 51, 100), (76, 185, 101, 150), (186, 304, 151, 200)],
    "no2_1h": [(0, 53, 0, 50), (54, 100, 51, 100), (101, 360, 101, 150), (361, 649, 151, 200),
               (650, 1249, 201, 300), (1250, 2049, 301, 500)],
}
DECIMALS = {"pm25_24h": 1, "pm10_24h": 0, "o3_8h": 3, "o3_1h": 3, "co_8h": 1, "so2_1h": 0, "no2_1h": 0}

CATEGORIES = ["Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy",
              "Very Unhealthy", "Hazardous"]
CATEGORY_UPPER = [50, 100, 150, 200, 300]  # an AQI of 50 is Good, 51 is Moderate, ...


def truncate(conc, decimals):
    """Cut (not round) to `decimals` places. The tiny epsilon stops 0.07 becoming 0.069 in floating point."""
    factor = 10 ** decimals
    return np.floor(np.asarray(conc, dtype=float) * factor + 1e-9) / factor


def sub_index(conc, pollutant):
    """AQI sub-index for one pollutant and averaging period, e.g. sub_index(35.9, "pm25_24h") -> 102."""
    table = np.array(BREAKPOINTS[pollutant], dtype=float)
    c_lo, c_hi, i_lo, i_hi = table.T
    c = truncate(np.clip(np.asarray(conc, dtype=float), 0, None), DECIMALS[pollutant])

    row = np.clip(np.searchsorted(c_lo, c, side="right") - 1, 0, len(table) - 1)
    index = (i_hi[row] - i_lo[row]) / (c_hi[row] - c_lo[row]) * (c - c_lo[row]) + i_lo[row]
    index = np.floor(index + 0.5)  # round half up

    if pollutant == "o3_1h":
        index = np.where(c < c_lo[0], np.nan, index)  # below 0.125 ppm: no 1-hour index
    if pollutant == "so2_1h":
        index = np.minimum(index, 200)
    index = np.where(np.isnan(c), np.nan, index)
    return _like(conc, index)


def overall_aqi(subs, required=("pm25_24h", "o3_8h")):
    """Max over the sub-indices (a DataFrame, one column per pollutant). Missing if a required one is."""
    aqi = subs.max(axis=1, skipna=True)
    return aqi.where(subs[list(required)].notna().all(axis=1))


def category(aqi):
    """EPA category name for each AQI value."""
    names = pd.cut(pd.Series(aqi, dtype=float), bins=[-np.inf] + CATEGORY_UPPER + [np.inf],
                   labels=CATEGORIES, right=True)
    return names if isinstance(aqi, pd.Series) else names.iloc[0] if np.ndim(aqi) == 0 else names.to_numpy()


def _like(original, values):
    """Return `values` in the same shape/type as the input (number, array, or Series)."""
    if isinstance(original, pd.Series):
        return pd.Series(values, index=original.index, name=original.name)
    return values.item() if np.ndim(values) == 0 else values
