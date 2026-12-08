"""Check src/features/aqi.py against EPA's worked examples and the table boundaries.

Run from the project root:   python -m pytest tests -q
Expected values come from reports/aqi-reference.md section 7 (EPA TAD worked examples).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "features"))
from aqi import category, overall_aqi, sub_index, truncate  # noqa: E402


# --- EPA worked examples (TAD pp. 15-16) ---------------------------------------------------
def test_epa_example_ozone_8h():
    # 8-hour O3 0.07853333 ppm truncates to 0.078 -> AQI 126 (EPA rounds 125.5 up to 126)
    assert sub_index(0.07853333, "o3_8h") == 126


def test_epa_example_three_pollutants():
    # O3 0.078 ppm -> 126, PM2.5 35.9 -> 102, CO 8.4 ppm -> 90; the AQI is the max: 126
    subs = pd.DataFrame({"o3_8h": [sub_index(0.078, "o3_8h")],
                         "pm25_24h": [sub_index(35.9, "pm25_24h")],
                         "co_8h": [sub_index(8.4, "co_8h")]})
    assert subs.iloc[0].tolist() == [126, 102, 90]
    assert overall_aqi(subs).iloc[0] == 126


def test_epa_example_ozone_1h_below_table_is_ignored():
    # A 1-hour O3 of 0.104 ppm is "disregarded" because the 1-hour table starts at 0.125
    assert np.isnan(sub_index(0.104, "o3_1h"))


def test_ozone_1h_follows_equation_1():
    # EPA's text says 0.162 -> 148, but Equation 1 gives 147.49 -> 147 (known EPA typo, see reference)
    assert sub_index(0.162, "o3_1h") == 147


# --- Table boundaries: equal to a breakpoint -> that index; truncation closes the gaps ------
@pytest.mark.parametrize("pollutant, conc, expected", [
    ("pm25_24h", 9.0, 50), ("pm25_24h", 9.1, 51), ("pm25_24h", 9.05, 50),  # 9.05 truncates to 9.0
    ("pm25_24h", 35.4, 100), ("pm25_24h", 35.5, 101), ("pm25_24h", 0.0, 0),
    ("pm10_24h", 54, 50), ("pm10_24h", 54.9, 50), ("pm10_24h", 55, 51),
    ("o3_8h", 0.054, 50), ("o3_8h", 0.0549, 50), ("o3_8h", 0.055, 51), ("o3_8h", 0.070, 100),
    ("co_8h", 4.4, 50), ("co_8h", 4.45, 50), ("co_8h", 4.5, 51),
    ("so2_1h", 35, 50), ("so2_1h", 36, 51),
    ("no2_1h", 100, 100), ("no2_1h", 101, 101),
])
def test_boundaries(pollutant, conc, expected):
    assert sub_index(conc, pollutant) == expected


def test_hazardous_and_above_500():
    assert sub_index(325.4, "pm25_24h") == 500
    assert sub_index(504, "pm10_24h") == 389       # inside the Hazardous row
    assert sub_index(500.0, "pm25_24h") == 848      # past 500: the last row is extended


def test_negatives_clip_to_zero_and_missing_stays_missing():
    assert sub_index(-0.9, "so2_1h") == 0            # without clipping, -0.9 would truncate to -1
    assert sub_index(-3.0, "pm25_24h") == 0
    assert np.isnan(sub_index(np.nan, "no2_1h"))


def test_truncate_handles_floating_point():
    assert truncate(0.07, 3) == 0.070                 # not 0.069
    assert truncate(35.99, 1) == 35.9


def test_series_in_series_out():
    s = pd.Series([9.0, 9.1, np.nan], index=[10, 11, 12], name="pm25_24h")
    out = sub_index(s, "pm25_24h")
    assert isinstance(out, pd.Series) and list(out.index) == [10, 11, 12]
    assert out.iloc[:2].tolist() == [50, 51] and np.isnan(out.iloc[2])


def test_overall_needs_pm25_and_ozone():
    subs = pd.DataFrame({"pm25_24h": [60, np.nan], "o3_8h": [40, 40], "no2_1h": [70, 70]})
    out = overall_aqi(subs)
    assert out.iloc[0] == 70 and np.isnan(out.iloc[1])


def test_categories():
    assert category(50) == "Good"
    assert category(51) == "Moderate"
    assert category(101) == "Unhealthy for Sensitive Groups"
    assert category(301) == "Hazardous"
