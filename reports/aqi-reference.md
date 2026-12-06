# AQI reference: breakpoints, rules, NowCast, county aggregation

Compiled 2026-12-05 from primary EPA / AirNow sources. Numbers are copied as published. Anything not confirmed in a source is marked **UNVERIFIED**; my own arithmetic or comparisons are marked **(derived)**.

---

## 1. Source documents

| Doc | ID / date | URL | Status |
|---|---|---|---|
| Technical Assistance Document for the Reporting of Daily Air Quality – the Air Quality Index (AQI) | **EPA-403/B-26-003, May 2026** | https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf (landing page: https://www.airnow.gov/publications/air-quality-index/technical-assistance-document-for-reporting-the-daily-aqi/) | **Current** (newer than the 2024 edition) |
| Same title, previous edition | EPA-454/B-24-002, May 2024 | Archived copy: https://web.archive.org/web/20260110072509/https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf | Superseded |
| Same title, older edition | EPA 454/B-18-007, Sept 2018 | https://www.airnow.gov/sites/default/files/2020-05/aqi-technical-assistance-document-sept2018.pdf | Superseded (pre-2024 PM2.5 breakpoints) |
| 40 CFR Part 58, Appendix G – Uniform AQI and Daily Reporting (the regulation) | Amended 89 FR 16403, Mar. 6, 2024 | https://www.ecfr.gov/current/title-40/chapter-I/subchapter-C/part-58/appendix-Appendix%20G%20to%20Part%2058 | Current |
| Final Updates to the AQI for Particulate Matter – Fact Sheet | Feb 2024 | https://www.epa.gov/system/files/documents/2024-02/pm-naaqs-air-quality-index-fact-sheet.pdf | Current |
| PM NAAQS final rule (Federal Register) | 2024-02637, Mar. 6, 2024 | https://www.federalregister.gov/documents/2024/03/06/2024-02637/reconsideration-of-the-national-ambient-air-quality-standards-for-particulate-matter | Not read in full |

**2024 → 2026 TAD differences** (derived, from a text diff of the two PDFs): new document number and date; "pregnant women" → "pregnant people" (Table 4 footnote); typo fixes in the worked example on p. 15 (`0.78` → `0.078`, `0.14` → `0.014`). That typo had been reported to EPA in a public Request for Correction: https://www.epa.gov/system/files/documents/2026-04/rfc-26004-technical-assistance-document-for-daily-air-quality-reporting.pdf. **Breakpoints, rules, and the NowCast text are identical in both editions.**

**What changed in 2024** (fact sheet + eCFR; AQI changes "effective May 6, 2024"):
- The annual PM2.5 NAAQS was lowered to 9.0 µg/m³. The Good/Moderate boundary moved: Good **0.0–12.0 → 0.0–9.0**, Moderate **12.1–35.4 → 9.1–35.4**.
- USG stays at 35.5–55.4, "because EPA retained the 24-hour fine PM standard of 35 micrograms per cubic meter."
- Upper PM2.5 categories: Unhealthy **55.5–150.4 → 55.5–125.4**; Very Unhealthy **150.5–250.4 → 125.5–225.4**; Hazardous **"250.5 to 350.4 and 350.5 to 500" → 225.5+**. "The Agency also combined two sets of breakpoints for the Hazardous category into one."
- In the table, Hazardous is now **one "301+" row for every pollutant**. The 2018 table had two rows (301–400 and 401–500). The AQI = 500 point is now set in a footnote (see §3.6).
  - (derived) For O3 1-hr and CO, the two old segments lay on one straight line, so their values don't change. For PM10 (old 425–504 and 505–604) they did not, so PM10 Hazardous values between the two ends change slightly. For example, PM10 = 504 gives 400 on the old table and 389 on the new one.
- Daily AQI reporting must now be "seven days a week" (previously five).
- Hourly data and the NowCast are "recommended but not required."

---

## 2. Breakpoint table (current)

Source: TAD May 2026, Table 6, p. 14, and eCFR App. G, Table 2 to §3.4. The values in the two are identical.

### 2a. Categories and colors
Source: TAD 2026 Tables 1–2, pp. 3–4. eCFR Table 1 gives the same names and colors.

| AQI | Category | Color | RGB | CMYK |
|---|---|---|---|---|
| 0–50 | Good | Green | 0, 228, 0 | 40, 0, 100, 0 |
| 51–100 | Moderate | Yellow | 255, 255, 0 | 0, 0, 100, 0 |
| 101–150 | Unhealthy for Sensitive Groups | Orange | 255, 126, 0 | 0, 52, 100, 0 |
| 151–200 | Unhealthy | Red | 255, 0, 0 | 0, 100, 100, 0 |
| 201–300 | Very Unhealthy | Purple | 143, 63, 151 | 5, 58, 0, 41 |
| 301+ | Hazardous | Maroon | 126, 0, 35 | 30, 100, 100, 30 |

### 2b. Concentration breakpoints

| AQI | O3 8-hr (ppm) | O3 1-hr (ppm) ¹ | PM2.5 24-hr (µg/m³) | PM10 24-hr (µg/m³) | CO 8-hr (ppm) | SO2 1-hr (ppb) | NO2 1-hr (ppb) |
|---|---|---|---|---|---|---|---|
| 0–50 Good | 0.000–0.054 | — | 0.0–9.0 | 0–54 | 0.0–4.4 | 0–35 | 0–53 |
| 51–100 Moderate | 0.055–0.070 | — | 9.1–35.4 | 55–154 | 4.5–9.4 | 36–75 | 54–100 |
| 101–150 USG | 0.071–0.085 | 0.125–0.164 | 35.5–55.4 | 155–254 | 9.5–12.4 | 76–185 | 101–360 |
| 151–200 Unhealthy | 0.086–0.105 | 0.165–0.204 | 55.5–125.4 | 255–354 | 12.5–15.4 | ³186–304 | 361–649 |
| 201–300 Very Unhealthy | 0.106–0.200 | 0.205–0.404 | 125.5–225.4 | 355–424 | 15.5–30.4 | ³305–604 | 650–1249 |
| 301+ Hazardous ⁴ | 0.201–(²) | 0.405+ | 225.5+ | 425+ | 30.5+ | ³605+ | 1250+ |
| **= 500** (footnote 4) | — (none given) | 0.604 | 325.4 | 604 | 50.4 | 1004 | 2049 |

Footnotes, quoted from eCFR App. G Table 2. The TAD 2026 wording is the same apart from minor symbols.
1. "Areas are generally required to report the AQI based on 8-hour ozone values. However, there are a small number of areas where an AQI based on 1-hour ozone values would be more precautionary. In these cases, in addition to calculating the 8-hour ozone index value, the 1-hour ozone index value may be calculated, and the maximum of the two values reported."
2. "8-hour O3 concentrations do not define higher AQI values (>301). AQI values > 301 are calculated with 1-hour O3 concentrations."
3. "1-hr SO2 concentrations do not define higher AQI values (≥200). AQI values of 200 or greater are calculated with 24-hour SO2 concentration."
4. "AQI values between breakpoints are calculated using equation 1 to this appendix. For AQI values in the hazardous category, AQI values greater than 500 should be calculated using equation 1 and the concentration specified for the AQI value of 500. The AQI value of 500 are as follows: O3 1-hour—0.604 ppm; PM2.5 24-hour—325.4 µg/m3; PM10 24-hour—604 µg/m3; CO ppm—50.4 ppm; SO2 1-hour—1004 ppb; and NO2 1-hour—2049 ppb."

**SO2 24-hour:** there is no separate 24-hr SO2 column. The SO2 rows marked ³ (186–304 is printed with the marker too) are, per footnote 3 and TAD p. 15–16, to be used with **24-hour average SO2** at AQI ≥ 200 / ≥ 305 ppb. Footnote 4 still labels the SO2 = 500 anchor "1-hour" (1004 ppb) as published. AirNow's calculator lists both "SO2 - Sulfur Dioxide (1hr avg)" and "SO2 - Sulfur Dioxide (24hr avg)" (https://www.airnow.gov/aqi/aqi-calculator-concentration/).

**Formatting note:** both the 2024 and 2026 TAD PDFs print the PM2.5 Unhealthy and Very Unhealthy cells as `(55.5 - 125.4)3` and `(125.5 - (225.4)3`. This looks like a leftover from the 2018 table, where footnote 3 concerned PM2.5. The eCFR shows plain `55.5-125.4` and `125.5—225.4`. The values are the same.

---

## 3. Calculation rules

Source: TAD 2026 §IV, pp. 13–17, and eCFR App. G §3.4.

### 3.1 Averaging period per pollutant (daily AQI)
- TAD p. 2: "It takes a full 24 hours to obtain an AQI value (that's 24 hourly values for PM or the max 1-hour or 8-hour value in a 24-hour period for other pollutants)".

| Pollutant | Daily AQI uses | Source |
|---|---|---|
| O3 | daily max 8-hr average. 1-hr is optional (see 3.3) | TAD Table 6 + footnote 1 |
| PM2.5, PM10 | 24-hr average | TAD Table 6 |
| CO | daily max 8-hr average | TAD Table 6 |
| SO2 | daily max 1-hr (below 305 ppb); 24-hr average at ≥ 305 ppb | TAD p. 15–16 |
| NO2 | daily max 1-hr | TAD Table 6 |

AirNow operational details (AirNow Tech forum, run by the AirNow program, not an EPA guidance document; https://forum.airnowtech.org/t/aqi-calculations-overview-ozone-pm2-5-and-pm10/168, posted July 5, 2016):
- O3: "The daily ozone AQI is calculated by taking the maximum 8 hour concentration from 07:00-23:00 LST." "There are 17 8-hour averages considered in each day." "Each 8-hour average requires 6 of 8 hours (75%) for a valid calculation." "75% or 13/17 of the 8-hour averages are needed for a valid daily ozone AQI calculation."
- PM: "24-hour concentration average from midnight to midnight (Local Standard Time)". "75%, or 18/24 hours of data are needed for a valid daily AQI calculation."
- Unclear in the post: whether "07:00-23:00" are the window **start** hours. **UNVERIFIED.**

### 3.2 Truncation, equation, rounding
- Step 1: "Identify the highest concentration among all of the monitors within each reporting area and truncate as follows:"

| Pollutant | Truncate to |
|---|---|
| O3 (ppm) | 3 decimal places |
| PM2.5 (µg/m³) | 1 decimal place |
| PM10 (µg/m³) | integer |
| CO (ppm) | 1 decimal place |
| SO2 (ppb) | integer |
| NO2 (ppb) | integer |

- Steps 2–4: find the two breakpoints that contain Cp, apply Equation 1, then "Round the index to the nearest integer."
- **Equation 1:** I_p = (I_Hi − I_Lo) / (BP_Hi − BP_Lo) × (C_p − BP_Lo) + I_Lo
  - C_p is the **truncated** concentration.
  - BP_Hi is the breakpoint ≥ C_p; BP_Lo is the breakpoint ≤ C_p.
  - I_Hi and I_Lo are the AQI values at those breakpoints.
- eCFR §3.4b: "If the concentration is equal to a breakpoint, then the index is equal to the corresponding index value in table 2."
- Truncation is what makes the table gapless. After truncation no value can fall between, for example, 9.0 and 9.1. (derived)
- Rounding ties: EPA's own example rounds 125.5 → **126** (half up). (TAD p. 15)

### 3.3 O3 1-hour vs 8-hour
- "You must calculate the 8-hour values, and you may also calculate the 1-hour values. If you calculate both, you must report the higher AQI value." (TAD p. 15)
- **Blank cells:** "Disregard numbers that have blank places in the table". For example, a 1-hr O3 of 0.104 ppm is disregarded "because it is less than 0.125ppm" (TAD p. 16). The 1-hr O3 index exists only from 0.125 ppm (AQI 101) upward.
- **8-hr above 0.200 ppm:** 8-hr O3 does not define AQI > 300. "AQI values of 301 or higher are calculated with 1-hour O3 concentrations" (TAD footnote 2).
- **No rule found** for an 8-hr O3 > 0.200 ppm when there is no 1-hr value. **UNVERIFIED** how EPA handles this.

### 3.4 SO2 1-hour / 24-hour rule (TAD pp. 15–16)
- "If you have a daily max 1-hour SO2 concentration below 305 ppb, then use the breakpoints in Table 6".
- "If you have a 24-hour average SO2 concentration greater than or equal to 305 ppb, then use the breakpoints in Table 6 … it will always result in a higher AQI value than a 1-hour value would."
- Edge case: "the daily max 1-hour concentration is at or above 305 ppb but … the 24-hour concentration is not above 305 ppb. If this happens, use 200 for the lower and upper AQI breakpoints (ILo and IHi) in Equation 1 … This effectively fixes the AQI value at 200 exactly".
- AQS description (https://aqs.epa.gov/aqsweb/documents/aqi/aqi_data.html, page dated 2015): "the SO2 AQI is a hybrid of two durations where the AQI values up through the 'Unhealthy' category are based on the 1-hour values and the values above that are based on the 24-hour values."

### 3.5 Overall AQI
- "The AQI is the highest value calculated for each pollutant" (TAD p. 13).
- The "main pollutant" is the pollutant with the highest index (TAD p. 2; eCFR §3.1).
- "the sub-indexes for PM10 and PM2.5 are to be considered separately" (eCFR §3.1).
- Rounding is per sub-index (step 4), then the max is taken.

### 3.6 Above the top breakpoint
- eCFR §3.4c: "If the concentration is larger than the highest breakpoint in table 2 … then the last two breakpoints in table 2 may be used when equation 1 … is applied."
- Footnote 4: values > 500 use Equation 1 with the AQI = 500 concentrations above. In practice the Hazardous segment runs 301 at its lower breakpoint to 500 at the footnote-4 concentration, and that line is extended past 500. (derived reading of footnote 4)
- 8-hr O3 has no AQI = 500 concentration.

---

## 4. NowCast

| Item | PM2.5 & PM10 | O3 |
|---|---|---|
| Purpose | Real-time hourly estimate of the 24-hr-based AQI | "a prediction of what the AQI would be for an 8-hour average centered on the current hour" (O3 white paper) |
| Current method since | PM2.5 Aug 1, 2013; PM10 Dec 9, 2014 (TAD p. 16) | Aug 1, 2019 (TAD p. 17) |
| Algorithm | Weighted average of past 12 h (below) | Partial least squares (PLS) regression of 8-hr rolling means on 1-hr values. Outer window "2-week period of hours (336)", inner window "4 day window of hours (n = 96)". |
| Minimum data | "2 of the last 3 hours of data must be valid" (TAD p. 17) | Each 8-hr mean needs 6/8 hours. Imputation is done only if no gap is longer than 7 h. ≤ 25% of rows may be dropped, otherwise a "surrogate" regression is used. "The current and previous 2 hours must not be NA." The NowCast must be > 0. |
| Sources | TAD 2026 pp. 16–17; EPA fact sheet (Dec 2014) https://19january2021snapshot.epa.gov/sites/static/files/2018-01/documents/nowcastfactsheet.pdf | TAD 2026 p. 17; white paper + R code: https://github.com/USEPA/O3-NowCast (WhitePaper.pdf) |

- NO2 and SO2: "Because the sub-indices for SO2 and NO2 are based on 1-hour averages, a NowCast is not needed for these pollutants" (TAD p. 3).
- CO: no NowCast is mentioned.
- AirNow's hourly file carries "Hourly NowCast AQI for ozone, PM10, and PM2.5, and Hourly AQI for NO2", plus raw hourly CO and SO2 without an AQI (https://docs.airnowapi.org/docs/HourlyAQObsFactSheet.pdf).

**PM NowCast steps** (TAD p. 16, verbatim summary), using the past 12 hourly values in µg/m³:
1. min and max of the 12 hours.
2. range = max − min.
3. scaled rate of change = range / max.
4. weight factor w = 1 − scaled rate. "The weight factor must be between 0.5 and 1. The minimum limit approximates a 3-hour average."
5. if w < 0.5, set w = 0.5.
6. multiply each hourly value by w^(hours ago), where the current hour = 0.
7. NowCast = Σ(products) / Σ w^(hours ago).
8. Convert to AQI.

**PM NowCast handling details** (AirNow Tech forum, https://forum.airnowtech.org/t/the-nowcast-for-pm2-5-and-pm10/172, July 15, 2016):
- raw hourly values are used without truncation.
- the NowCast is truncated to 0.1 µg/m³ for PM2.5 and 1 µg/m³ for PM10, then converted to AQI, and the AQI is rounded.
- missing hours are left out of both sums.
- AirNow stores negative raw values "typically greater than -5" and sets NowCast values "between 0 and -5" to 0 for the AQI (HourlyAQObsFactSheet).

---

## 5. County daily AQI in EPA AirData

- **Rule (AQS AQI data page, https://aqs.epa.gov/aqsweb/documents/aqi/aqi_data.html, dated Oct 22, 2015):** "To calculate the AQI value for a county, the AQI value for each monitor collecting sufficient data in the county for that day is examined and the highest reported AQI value becomes the 'defining' AQI value for the county."
- **AirData FAQ (https://www.epa.gov/outdoor-air-quality-data/why-do-you-use-highest-summary-statistic-aqiconcentration-among-all):** "we do typically use the highest daily AQI value among all monitors in each area to represent that area. This practice is consistent with the national ambient air quality standards which strive to ensure that all monitors in an area individually meet the standard."
- **Files (https://aqs.epa.gov/aqsweb/airdata/download_files.html):** "AQI is calculated each day for each monitor for the Criteria Gases and PM10 and PM2.5 (FRM and non FRM)… There are also daily summary files that show the AQI by CBSA or county. These have one record per day per CBSA or county."
- `daily_aqi_by_county_2024.csv` columns, as downloaded: `State Name, county Name, State Code, County Code, Date, AQI, Category, Defining Parameter, Defining Site, Number of Sites Reporting`.
- **SO2:** in the 2024 county file, "Defining Parameter" takes only the values CO, NO2, Ozone, PM10, PM2.5. No SO2 appears (observed in the 2024 file).
- **SO2 in AirData reports (https://www.epa.gov/outdoor-air-quality-data/about-airdata-reports):** "As of Dec 8, 2021, SO2 is no longer included in this report because SO2 concentrations tend to be very localized". That this also applies to the daily_aqi_by_county files is **UNVERIFIED** as an official statement, but it matches what the 2024 file shows.
- **"Sufficient data" per monitor-day:** the exact completeness rule AQS applies is **UNVERIFIED**. AirNow's own rules are in §3.1.
- **Daily summary files:** the per-pollutant monitor AQI is the "AQI" column: "The Air Quality Index for the day for the pollutant, if applicable" (https://aqs.epa.gov/aqsweb/airdata/FileFormats.html).

---

## 6. Implications for an hourly AQI proxy (facts, no recommendation)

- **What EPA counts as an AQI:** the official AQI is a daily value. EPA: "It takes a full 24 hours to obtain an AQI value" (TAD p. 2). The NowCast fact sheet says the PM AQI uses "a 24-hour average, meaning the true AQI can't be calculated until that period is over." An hourly value built from the tables is therefore a proxy. EPA's own hourly product is the NowCast AQI (O3/PM) plus the 1-hr NO2 AQI.

**Hourly breakpoints by pollutant**

| Pollutant | Has hourly breakpoints? |
|---|---|
| NO2 | Yes: 1-hr, full range |
| SO2 | Yes: 1-hr up to AQI 200 / 304 ppb. Above that the table needs 24-hr averages. |
| O3 | 1-hr only from 0.125 ppm (AQI ≥ 101). Below that, 1-hr values have no index. |
| PM2.5 | No: needs a 24-hr average |
| PM10 | No: needs a 24-hr average |
| CO | No: needs an 8-hr average |
| O3 (base index) | No: needs an 8-hr average |

**Options for the proxy**

| Option | What it is | Pros | Cons |
|---|---|---|---|
| (a) Raw hourly values in the standard tables | Plug each hour's concentration straight into the breakpoints | Simplest; no lag; one value per hour | Units don't match the averaging time for PM, CO and 8-hr O3 (hourly peaks give higher, noisier indices). Low hourly O3 must use the 8-hr column because the 1-hr column is blank below 0.125. Not comparable to the AirData daily AQI. |
| (b) Rolling averages matching each averaging period | e.g. trailing 8-h O3/CO, trailing 24-h PM, 1-h NO2/SO2 | Consistent with the breakpoints' averaging times | Smooth and lagged (a 24-h PM mean reacts slowly). Needs completeness rules (e.g. EPA-style 75%: 6/8 h, 18/24 h). The window choice (trailing vs centered) is not set by EPA for hourly use. The SO2 ≥ 305 ppb rule needs a 24-h mean. |
| (c) NowCast for PM (and O3) | PM: 12-h weighted average (above). O3: PLS method. | This is what EPA/AirNow publish hourly; it is documented; PM NowCast is simple. | O3 NowCast needs a 2-week rolling regression (complex; R reference code only). CO has no NowCast. Using NowCast for PM but not O3 would mix methods. |

**Other facts that matter whatever the choice**
- **County max:** TAD step 1 takes the "highest concentration among all of the monitors" per pollutant. AirData takes the highest monitor AQI.
  - (derived) Per pollutant and per time step these are the same, because the index never decreases as concentration rises.
  - (derived) Max-then-average and average-then-max are **not** the same for options (b)/(c). Applying the county max to hourly values first and then averaging can differ from averaging each monitor first and then taking the max.
- **Overall AQI:** truncate, compute each sub-index, round, take the max. PM2.5 and PM10 are separate sub-indices.

---

## 7. EPA worked examples usable as tests

| # | Inputs | Expected (as published) | Source | Note |
|---|---|---|---|---|
| 1 | O3 8-hr 0.07853333 ppm | truncate → 0.078; **126** (125.5 rounded up) | TAD 2026 p. 15 | Confirms truncation and half-up rounding. The 2024 edition printed typos in the intermediate math but the same result (RFC 26004). |
| 2 | O3 8-hr 0.078 ppm; PM2.5 35.9 µg/m³; CO 8.4 ppm | O3 **126**, PM2.5 **102**, CO **90**; AQI **126**, main pollutant O3 | TAD 2026 p. 15 | Arithmetic checks: 125.5, 101.98, 90.0 (derived) |
| 3 | O3 1-hr 0.162 ppm; O3 8-hr 0.078 ppm | 1-hr **148**, 8-hr 126; index **148** | TAD 2026 p. 15 (same in 2018) | ⚠ Equation 1 gives 49/0.039 × 0.037 + 101 = **147.49 → 147**, not 148 (derived). EPA's published 148 does not match its own formula. |
| 4 | O3 1-hr 0.104 ppm; O3 8-hr 0.078 ppm | 1-hr disregarded (blank cell); **126** | TAD 2026 p. 16 | Tests the blank-cell rule |
| 5 | PM2.5 hourly, hours ago 0–11: 21, missing, 35, 49.2, 48.6, 53.7, 66.2, 69.2, 64.9, 50, 43, 34.9 | w = 0.5 (raw 0.3035); NowCast 28.4098 → **28.4 µg/m³**; AQI **87** | AirNow Tech forum (not an EPA guidance doc): https://forum.airnowtech.org/t/the-nowcast-for-pm2-5-and-pm10/172 | (derived) 87 matches the **2024** PM2.5 breakpoints (86.96). The 2012 table would give 85. Missing hour excluded from both sums. |
| 6 | Any concentration exactly at a breakpoint (e.g. PM2.5 9.0 → 50, 9.1 → 51; NO2 100 → 100) | the table's index value | eCFR §3.4b rule | Boundary tests built from the rule, not a published example |
| ✗ | eCFR §3.4d: PM10 210, O3 1-hr 0.156, O3 8-hr 0.130 → "206" | **Do not use.** | eCFR App. G | The example's 8-hr O3 breakpoints "0.116 ppm and 0.374 ppm" are not in the current Table 2. Its equation images are not in the text. (derived) The current table gives PM10 128, O3 1-hr 140, O3 8-hr 226. |

No published EPA worked example was found for PM10, NO2, SO2 (including the 24-hr rule), values above 500, or the O3 NowCast numeric output.
