# Working report: AQI forecasting with recurrent networks

Source material for the final report: every fact, number, decision, and caveat, in the order the work was done.
All numbers below were re-checked against the raw files on 2026-12-05.

Status (2026-12-08): Phases 1–3 done; models trained and evaluated (sections 3.13–3.14); slide deck at `reports/presentation.pptx`. **Forecast unit changed from one site to one county** (section 3.0).

AI use (disclose in the report): from 2026-12-05, sprint mode. The AI writes data plumbing (loading, coverage, joins, AQI function, windowing, evaluation helpers); the student writes the recurrent models and makes the design decisions. See CLAUDE.md.

---

## 0. Project in one paragraph

Forecast the hourly Air Quality Index (AQI) of **one US county** for each of the next 24 hours (t+1 … t+24) from the previous 48 hours (t−47 … t) of EPA pollutant and weather readings plus calendar features. Compare a persistence baseline and linear regression against a vanilla RNN, LSTM, and GRU. Metrics: MAE and RMSE per horizon, R², AQI category accuracy. One chronological train/validation/test split with early stopping.

Sprint scope (decided 2026-12-05, see the decisions log):
- Random forest, seq2seq LSTM, and multi-county training only if time allows.
- Walk-forward cross-validation, which the proposal planned for tuning, becomes future work.

---

## 1. Data source

| Item | Value |
|---|---|
| Provider | US EPA Air Quality System (AQS), via AirData "Pre-Generated Data Files" |
| Listing page | https://aqs.epa.gov/aqsweb/airdata/download_files.html |
| File URL pattern | `https://aqs.epa.gov/aqsweb/airdata/<filename>` |
| Granularity | Hourly; one row per site × instrument (POC) × parameter × hour |
| EPA data date | Listing says "As of 2026-06-25" for every file used |
| Download dates | `hourly_88101_2024`: 2026-11-28. The other 19 files: 2026-12-05 |
| Storage | `data/raw/`, not in git (too large). Files are never edited. |

### Parameters used

| Group | Parameter | Code / file key |
|---|---|---|
| Pollutant | PM2.5 (FRM/FEM) | 88101 |
| Pollutant | PM10 | 81102 |
| Pollutant | Ozone (O3) | 44201 |
| Pollutant | Nitrogen dioxide (NO2) | 42602 |
| Pollutant | Sulfur dioxide (SO2) | 42401 |
| Pollutant | Carbon monoxide (CO) | 42101 |
| Weather | Temperature | TEMP |
| Weather | Relative humidity + dew point | RH_DP |
| Weather | Wind speed + direction | WIND |
| Weather | Barometric pressure | PRESS |

---

## 2. Phase 1.1 — Exploring one file (`hourly_88101_2024.zip`)

### 2.1 Loading

- `pd.read_csv` reads the `.zip` directly; no unzip step.
- Path from the notebook: `../data/raw/hourly_88101_2024.zip`. A notebook's working directory is the `notebooks/` folder, so `..` goes up to the project root. (A path starting with `/` points to the drive root and failed with `FileNotFoundError`.)
- First download was the wrong file: `daily_88101_2024.zip` (8 MB, one average per site per day). The project needs hourly, so it was replaced with `hourly_88101_2024.zip` (~63 MB zipped). Both load without errors, so you only notice by checking the name and size.

### 2.2 Size and structure

| Measure | Value |
|---|---|
| Rows | 8,139,551 |
| Columns | 24 |
| Memory when fully loaded | 2.9+ GB (`df.info()`; the "+" means text columns weren't fully counted, so the real figure is higher) |
| Sites | 925 |
| Site × instrument (POC) series | 1,025 |
| States / territories | 53 |
| Local date range | 2024-01-01 to 2024-12-31 |
| Median hours per site | 8,603 |

`DtypeWarning` on load: column 17 `Qualifier` has mixed types. pandas reads large files in chunks and guesses a type per chunk. Most rows are blank (NaN, a float) and some hold text codes (`IT`, `IH`, …), so the column ends up mixed. Fix later with `dtype={"Qualifier": str}`.

### 2.3 Column map (from `df.info()`)

| # | Column | Type | Role |
|---|---|---|---|
| 0–2 | State Code, County Code, Site Num | int | **Site ID** (all three together) |
| 3 | Parameter Code | int | What is measured (always 88101 in this file) |
| 4 | POC | int | **Instrument** at the site (Parameter Occurrence Code) |
| 5–6 | Latitude, Longitude | float | Location |
| 7 | Datum | text | Coordinate datum |
| 8 | Parameter Name | text | Readable name of the parameter |
| 9–10 | Date Local, Time Local | text | Local **standard** time |
| 11–12 | Date GMT, Time GMT | text | **Timestamp used for joining** |
| 13 | Sample Measurement | float | **The reading** (PM2.5 concentration) |
| 14 | Units of Measure | text | Micrograms/cubic meter (LC), the only unit in the file |
| 15 | MDL | float | Method detection limit |
| 16 | Uncertainty | float | Empty in all 8.1 M rows |
| 17 | Qualifier | mixed | Data flags (events, QA) |
| 18 | Method Type | text | FRM / FEM / … |
| 19 | Method Code | int | Instrument method (needed for the 236/238 advisory) |
| 20 | Method Name | text | Readable method |
| 21–22 | State Name, County Name | text | Readable location |
| 23 | Date of Last Change | text | When EPA last edited the row |

### 2.4 Site identity

- `Site Num` alone is **not** unique: site 10 exists in many counties and states.
- Site ID = `State Code` + `County Code` + `Site Num`, written `S-CCC-NNNN` (e.g. 1-55-10).
- `df[["State Code", "County Code", "Site Num"]].drop_duplicates()` → **925 rows = 925 sites**. Each row of that result is a site, not an hour.
- After `drop_duplicates()`, rows keep their original index labels (0, 7632, 16130, …). Use `.loc[label]` to select by label and `.iloc[position]` to select by position. They no longer agree after filtering.

### 2.5 Timestamps: GMT vs. local

- EPA defines `Time Local` as "the time of day that sampling began on a 24-hour clock in Local Standard Time" ([FileFormats](https://aqs.epa.gov/aqsweb/airdata/FileFormats.html)). So:
  - it does *not* shift for daylight saving, and DST is not a reason to avoid it;
  - a row stamped 13:00 is the hour **13:00–13:59**, labelled by its start.
- **Reason to use GMT for joining and windowing:** the 925 sites span **7 UTC offsets** (−10 Hawaii, −9 Alaska, −8, −7, −6, −5, and −4 Puerto Rico / Virgin Islands). GMT puts every site on one clock.
- Files are split by **local** year. At site 1-55-10 (Alabama, GMT−6), local midnight on 1 Jan is 06:00 GMT, so the GMT range is 2024-01-01 06:00 → 2025-01-01 05:00. That span is still exactly one year: both ends shift by 6 hours.
- **Calendar features** (hour of day, weekday, season) must come from **local** time, because the daily pollution cycle follows local time. At 1-55-10, GMT 00:00 = 18:00 local.

### 2.6 Example site explored in 1.1: 1-55-10

(Explored as a single site before the switch to a county. Its county, Etowah, AL, isn't necessarily the pilot county.)

| Item | Value |
|---|---|
| Location | Etowah County, Alabama (33.98821, −85.992556) |
| UTC offset | −6 |
| Instruments | 1 (POC 3). Checked directly: unique `POC` count = 1 |
| Method | 209, Met One BAM-1022 (beta attenuation) |
| MDL | 5.0 µg/m³ |
| Hours with data | **8,661 of 8,784 = 98.6 %** |
| Hours missing | 123 |
| Duplicate GMT hours | None (unique (Date GMT, Time GMT) pairs = 8,661 = row count) |

Where 8,784 comes from: 2024 is a **leap year** (29 February), so it has 366 days × 24 h = **8,784 hours** (a normal year has 365 × 24 = 8,760).

Why the POC check matters: no duplicate hours doesn't prove there is one instrument, because two instruments could cover different months. Counting unique POC values proves it.

**Readings at 1-55-10 (µg/m³):** mean 8.73, std 6.16, min −9.0, 25 % 5.0, median 8.0, 75 % 11.8, max 104.0.

**Gaps at 1-55-10:** 35 gaps covering 123 missing hours.

| Gap length (h) | 1 | 2 | 3 | 4 | 7 | 16 | 43 |
|---|---|---|---|---|---|---|---|
| Count | 17 | 8 | 4 | 3 | 1 | 1 | 1 |

- A 3-hour fill limit would cover **29 of 35** gaps.
- The longest outage is 43 h, starting 2024-11-18 23:00 GMT.
- Windows (48 in + 24 out = 72 h) must not span the long outages. This is a decision for 1.3.

**Flags at 1-55-10:** `IT` (wildfire) 72 rows, `IH` (fireworks) 5 rows.

**Negative readings at 1-55-10:** 235. The instrument can read slightly below zero near the detection limit (noise around zero). But **17** readings are below −MDL (< −5.0), which is outside that noise band. This is a decision for 1.3.

### 2.7 Whole-file data-quality findings (2024 PM2.5)

| Finding | Value | Consequence |
|---|---|---|
| Sites with > 1 POC | 98 (max 3 at one site) | No longer matters: the county value is the max over all monitors (section 3.0) |
| Rows with Method Code 236 or 238 | 113,846 rows at 30 sites | Drop them (EPA PM2.5 advisory, below) |
| Negative readings | 211,323 | Rule needed (1.3) |
| Readings below −MDL | 12,807 | Likely invalid; rule needed (1.3) |
| Readings > 500 µg/m³ | 54 (max 1,435) | Check whether these are real events (wildfire) or errors |
| Rows with any Qualifier | 651,903 | Most common: `2`, `6`, `IT`, `QX`, `IF`, `1`, `SX`, `IM`. Look up codes in the AQS qualifier table |
| Uncertainty column | Empty | Ignore it |

**EPA PM2.5 Data Advisory (26 Aug 2024):** exclude data from method codes **236** (Teledyne T640) and **238** (T640X). The advisory names the updated FEM codes **636** and **638**.

What the files actually show: the 236/238 rows are paired with codes **736/738**, not 636/638.

| Method code | 2023 rows | 2024 rows |
|---|---:|---:|
| 236 | 1,436,580 | 69,299 |
| 736 | 1,437,056 | 67,915 |
| 238 | 673,538 | 44,547 |
| 738 | 669,125 | 34,381 |
| 636 | 845,918 | 2,488,972 |
| 638 | 563,777 | 1,637,575 |

- The 736/738 rows are reported on a separate POC; e.g. site 1-73-1010 has POC 3 with method 238 and POC 23 with method 738.
- 99.7 % of the 236/238 site-hours also have a reading under another method. So dropping 236/238 loses only 5,000 county-hours (2023) and 3,173 (2024) that existed nowhere else.
- The drop is still correct; just don't claim the duplicates are under 636/638.

### 2.8 Phase 1.1 checklist (all done)

- [x] Downloaded `hourly_88101_2024.zip`, loaded it in `notebooks/eda.ipynb`
- [x] Identified the site-ID, instrument, timestamp, and measurement columns
- [x] Explained GMT vs. local; counted sites (925); measured one site's coverage (98.6 %)
- [x] Fixed the GMT reasoning (time zones, not DST); counted POCs directly; explained 8,784
- [x] Restart and Run All; pyarrow installed
- [x] Committed (`2bbbf4d`, `106ea25`) and pushed

### 2.9 Lessons from 1.1 (from the learning log)

- Relative paths: `..` = one folder up; a leading `/` makes a path absolute.
- Check the file name and size against the task; the wrong file can load silently.
- A unique ID can be a combination of columns.
- An assignment prints nothing; a cell shows only its last line. Output on screen ≠ what's in memory. An empty `[ ]` means the cell hasn't run this session.
- `.loc` = by label, `.iloc` = by position.

> **For you to write (final-report prose):** why GMT for joining but local time for features; why the site ID is three columns; what 98.6 % coverage means for a 72-hour window.

---

## 3. Phase 1.2 — Pick a pilot county (in progress)

### 3.0 Why one county instead of one site

The AQI formula needs all six pollutants. Sites that measure all six are rare:

| | 2023 | 2024 |
|---|---:|---:|
| Sites with PM2.5 | 864 | 925 |
| Sites with PM10 | 460 | 469 |
| Sites with O3 | 1,228 | 1,242 |
| Sites with NO2 | 446 | 460 |
| Sites with SO2 | 409 | 394 |
| Sites with CO | 246 | 236 |
| Sites with **all 6** | **46** | **47** |
| Sites with PM2.5 + O3 | 495 | 522 |
| Sites with PM2.5 + O3 + NO2 | 217 | 231 |
| **Counties** with all 6 somewhere in the county | **67** | **65** |
| Monitoring sites per such county (median) | 5 | 5 |

- Counts = "at least one reading that year"; PM2.5 before the 236/238 drop.
- Counties with all 6 in **both** years: **63**. These are the candidates in `reports/tables/county_candidates.csv`.

Decision (2026-12-05): the forecast unit is **one county**.
- More candidates: CO can come from one site and SO2 from another.
- Holes at one site are filled by another site in the county, so there are more complete 72-hour windows.
- Weather from any station in the county counts.
- It matches the proposal's risk mitigation: "add observations from nearby stations".
- It moves toward the county map view (future work: run the pipeline for every county).
- The models are unchanged: still one hourly series.

How sites are combined (default, to confirm in 1.3): per pollutant and hour, take the **max** across the county's monitors. This mirrors EPA's county AQI, which reports the worst monitor. Weather: mean across stations.

Risk: if a high-reading site goes offline, the county max drops without the air changing (a level shift). Coverage floors are set per county; check monitors' first/last hours.

Rejected alternative: **statewide**. EPA doesn't report a state AQI. A state max would mostly track whichever corner had a fire, and it breaks the proposal's "join by site/nearby stations" method. The defensible way to scale up is training on several counties (the proposal's extension).

### 3.1 Downloaded files (20 files, 870 MB zipped)

All 20 were checked: the zip opens; size matches EPA's listing; the row count matches the listing exactly; all 20 have the same 24 columns; each holds the expected parameter codes.

| File | 2023 rows | 2024 rows | 2023 MiB | 2024 MiB |
|---|---:|---:|---:|---:|
| `hourly_88101` PM2.5 | 9,350,315 | 8,139,551 | 73.4 | 63.3 |
| `hourly_81102` PM10 | 3,560,663 | 3,870,976 | 27.5 | 30.6 |
| `hourly_44201` O3 | 9,025,194 | 8,995,978 | 65.6 | 65.3 |
| `hourly_42602` NO2 | 3,590,973 | 3,547,016 | 28.0 | 27.7 |
| `hourly_42401` SO2 | 3,315,631 | 3,108,105 | 21.3 | 19.9 |
| `hourly_42101` CO | 1,855,080 | 1,715,483 | 13.5 | 12.5 |
| `hourly_TEMP` | 8,640,474 | 7,792,861 | 61.8 | 56.0 |
| `hourly_RH_DP` | 3,875,458 | 3,809,918 | 28.6 | 28.1 |
| `hourly_WIND` | 10,796,347 | 10,795,568 | 85.1 | 85.1 |
| `hourly_PRESS` | 2,554,995 | 2,671,651 | 17.5 | 18.5 |
| **Total** | **56,565,130** | **54,447,107** | **422.4** | **407.1** |

**Scale: 111,012,237 rows; 869.7 MB zipped (829.4 MiB; the table above is in MiB = 2²⁰ bytes).**
- The proposal estimated ~54 M rows and ~0.4 GB for the ten 2024 files.
- The actual 2024 figures are 54.4 M rows and 426.8 MB.

Note on `reports/tables/units.csv`: the PM2.5 row count there (15,265,902 for both years) is **after** the 236/238 drop. The raw total is 17,489,866.

### 3.2 Weather files hold two parameters each

| File | Parameter Code | Meaning | 2023 rows | 2024 rows |
|---|---|---|---:|---:|
| WIND | 61103 | Wind Speed – Resultant | 5,398,564 | 5,386,319 |
| WIND | 61104 | Wind Direction – Resultant | 5,397,783 | 5,409,249 |
| RH_DP | 62201 | Relative Humidity | 3,572,277 | 3,514,368 |
| RH_DP | 62103 | Dew Point | 303,181 | 295,550 |

- Split these files by `Parameter Code` before counting or joining.
- Dew point is about 12× rarer than RH, so a rule requiring dew point would exclude most sites. RH (or dew point derived from RH + temperature) is the realistic choice.
- The files use the "resultant" (vector-averaged) wind codes 61103/61104, not the scalar codes 61101/61102.

### 3.3 Memory plan

- Loading the PM2.5 file whole takes 2.9+ GB. All 20 files whole would need roughly 10× that.
- Plan: **one file at a time** → load only the needed columns (`usecols`, a **list** of names) → set types up front (`dtype`, e.g. `Qualifier` as text) → reduce to a small summary → save the summary → `del` the DataFrame → next file.
- Columns needed for coverage counting:
  - `State Code`, `County Code`, `Site Num` (site)
  - `POC` (instrument)
  - `Date GMT`, `Time GMT` (hour)
  - `Sample Measurement` (reading)
  - `Parameter Code` (to split WIND and RH_DP)
  - `Method Code` (PM2.5 only, for the 236/238 drop)

### 3.4 Remaining 1.2 steps

See [ROADMAP.md](../ROADMAP.md), section 1.2 (tagged [AI] / [You]).

- Coverage is measured three ways:
  - per monitor;
  - per county, per pollutant: hours with ≥ 1 monitor reading;
  - **jointly**: hours where all six pollutants have a county value at the same time.
- Joint coverage is the number that matters, because the AQI for an hour needs all six.
- The per-site "one POC per site" step from the site plan is no longer needed: the county max is taken over all monitors.

### 3.5 Results

Produced by `src/data/coverage.py` (2.5 min, peak ~8 GB RAM). An independent re-derivation reproduced every number below.

**Units:** one unit per parameter across both years (`reports/tables/units.csv`).

**Thresholds** (out of the 63 counties with all 6 pollutants in both years; each value is the worse of 2023 and 2024):

| Floor | Every pollutant ≥ floor | All 6 at the same hour | All 6 + weather at the same hour |
|---|---:|---:|---:|
| 75 % | 44 | 37 | 20 |
| 85 % | 34 | 31 | 18 |
| 90 % | 33 | 28 | 13 |
| 95 % | 23 | 15 | 8 |

"Weather" = temperature, RH, wind speed, wind direction, pressure. Dew point is excluded because few counties report it.

**Counties with ≥ 95 % joint coverage of all 6 pollutants + weather:**

| County | State-county code | Pollutant sites | Joint all 6 + weather |
|---|---|---:|---:|
| Los Angeles, CA | 06-037 | 14 | 99.9 % |
| Riverside, CA | 06-065 | 13 | 98.4 % |
| San Bernardino, CA | 06-071 | 15 | 97.7 % |
| Harris, TX | 48-201 | 20 | 97.5 % |
| Hamilton, OH | 39-061 | 6 | 97.1 % |
| Cook, IL | 17-031 | 16 | 96.9 % |
| Clark, NV | 32-003 | 18 | 95.2 % |
| St. Louis City, MO | 29-510 | 4 | 95.1 % |

Next tier: Fresno CA 94.1, Mecklenburg NC 92.5, Maricopa AZ 92.2 (100 % on pollutants, weather lower), District of Columbia 91.0, Wayne MI 90.3.

**Size matters with "max across monitors":** a larger county means a max over a larger area.
- Los Angeles (~4,000 sq mi, coast to desert) and San Bernardino (the largest US county) mix very different air.
- Hamilton (6 sites) and St. Louis City (4 sites) are compact: their max is close to "one city's air".

**Edge case:** Idaho County, ID (16-049) shows coverage of 100.01 % (8,761 of 8,760 h) for temp, RH, and pressure. The county spans two time zones, and files are split by local year. It isn't a candidate, so this has no effect.

**Rule (student, 2026-12-05):** all 6 AQI pollutants and weather present at the same hour in ≥ 95 % of hours in both 2023 and 2024. Among those, the county containing its state's largest city, with the most monitoring sites.

**Chosen county: Harris County, Texas (48-201), Houston.**
- Passes 95 %: joint coverage of all 6 + weather 97.5 % (worse year).
- Largest city in Texas (4th largest in the US); a typical mega city.
- Most sites of the 8 that pass (20 pollutant sites).
- Weather coverage ≥ 99.4 % for every variable.
- Presentation angle: the petrochemical industry makes SO2 and ozone matter, so all six pollutants are relevant.
- Not chosen: Clark NV (18 sites; desert, not a typical city); Cook IL (16 sites; runner-up); Los Angeles (most coverage, fewer sites, very large area). Connecticut counties fail: each lacks one pollutant (Fairfield no CO, Hartford no SO2, New Haven no PM10).
- Local time: Central Standard Time, GMT−6.

### 3.6 Harris County data, inputs to the 1.3 decisions

Extract: `src/data/extract_county.py` → `data/interim/county_48_201_raw.parquet`. That's 1,943,924 rows (every Harris monitor-hour from the 20 files), extracted in 107 s. The period is 2023-01-01 06:00 → 2025-01-01 05:00 GMT = 17,544 hours.

**Monitors:**

| Variable | Monitors | Changes during the period |
|---|---:|---|
| PM2.5 | 12 | Site 1035 starts 2024-10-16; site 1039 switches instrument (POC 4 → 26 → 6) in 2023, continuous |
| PM10 | 3 | Site 46 stops 2024-07-01; site 1035 starts 2024-10-16; site 1039 POC 6 starts 2023-03-16 |
| O3 | 17 | none |
| NO2 | 14 | none |
| SO2 | 4 | none |
| CO | 3 | none |
| Temperature | 20 | Site 60 stops 2023-04-18, site 417 starts 2023-04-19 (relocation) |
| RH | 6 | none |
| Wind speed / direction | 18 | Only 10 of 18 stations report Feb–Jul 2023; 3 sites start Jul–Aug 2023 (mean shift −0.29 kt) |
| Pressure | 4 | none |

**Max vs mean across monitors:**

| Pollutant | Monitors per hour (median) | Avg. hourly max | Avg. hourly mean | Max ÷ mean |
|---|---:|---:|---:|---:|
| PM2.5 (µg/m³) | 9 | 16.9 | 10.7 | 1.6 |
| PM10 (µg/m³) | 2 | 41.3 | 33.3 | 1.2 |
| O3 (ppm) | 17 | 0.035 | 0.026 | 1.4 |
| NO2 (ppb) | 13 | 21.6 | 8.9 | 2.4 |
| SO2 (ppb) | 4 | 0.42 | −0.03 | — |
| CO (ppm) | 3 | 0.56 | 0.35 | 1.6 |

**Gaps** (all 11 model variables present in the same hour: 97.9 %; 228 gaps, 362 missing hours):

| Gap length | 1 h | 2 h | 3 h | 4–5 h | 62 h |
|---|---:|---:|---:|---:|---:|
| Count | 161 | 60 | 5 | 1 | 1 |

- The 62-hour joint gap starts 2024-07-08 12:00 GMT: **Hurricane Beryl** made landfall and caused widespread power outages in Houston.
  - Several variables go missing, not only SO2: SO2 62 h, PM10 57 h, pressure 52 h, CO 27 h, PM2.5 10 h, and RH.
- The other long gaps (one 4 h, the 3 h ones) are mostly PM10.
- No duplicate monitor-hours. No hole or overlap where the 2023 and 2024 files meet (2024-01-01 06:00 GMT).

| Fill gaps up to | Usable hours | Complete 72-hour windows |
|---|---:|---:|
| 0 h | 97.9 % | 49.7 % |
| 1 h | 98.9 % | 83.4 % |
| 3 h | 99.6 % | 98.8 % |
| 6 h | 99.6 % | 99.2 % |

**Negatives:**

| Pollutant | Readings < 0 | Readings < −MDL |
|---|---:|---:|
| SO2 | 32,781 of 65,629 (50 %) | 0 |
| NO2 | 4,222 | 0 |
| PM2.5 | 2,099 | 134 |
| O3 | 460 | 0 |
| CO | 22 | 0 |
| PM10 | 0 | (8,606 artefact: site 46 reports MDL = −50) |

**Qualifiers:** Harris has **none** in any file. This was verified against the raw PM2.5 2024 file read independently.

### 3.7 Validation of the 1.3 decisions (four independent agent reviews, 2026-12-06)

**Max across monitors matches EPA's official numbers.**
- Compared against EPA's own `daily_aqi_by_county` file for Harris (2023–2024).
- Method: max over sites of each site's local-day PM2.5 mean (≥ 18 of 24 h).
- Result: matches the official AQI exactly on **81.6 %** of the 474 days where PM2.5 set the county AQI, and is never higher.
- Most misses (81 of 87) are days set by site 1035, whose PM2.5 filter FRM (method 145) and 88502 monitor aren't in our hourly 88101 file. The shortfall has a median of 2 AQI points (max 22); the category differs on 9 days.
- EPA's official county AQI also uses the near-road-like site 1052 ("Houston North Loop", next to I-610) and the non-FRM PM10 TEOM at site 46.
- So max is EPA practice here, not just our choice.

**Which pollutant sets the hourly AQI proxy** (raw hourly values in the tables):

| Pollutant | Hours | Share |
|---|---:|---:|
| PM2.5 | 14,476 | 82.5 % |
| O3 | 2,056 | 11.7 % |
| PM10 | 1,007 | 5.7 % |
| NO2 | 4 | ~0 % |
| SO2 | 1 | ~0 % |
| CO | 0 | 0 % |

- SO2's AQI is 0 in 87.5 % of hours, and above 50 in one hour only (94 ppb at site 1035, 2024-01-13).

**Which monitor is the max most often:**
- NO2: site 1052 in 47 % of hours, site 1066 in 20 %.
- CO: site 1052 in 85 %.
- PM10: site 46 in 60 %.
- PM2.5: site 46 in 22 %, site 1052 in 20 %.
- O3: spread out (site 1017 highest, at 21 %).

**PM10 is the weakest series.**
- Site 46 uses a Texas-modified TEOM (method 879, non-FRM), reports MDL −50, and reads whole numbers only.
- It reads 1.58× the FEM at site 1039 (median ratio), with a correlation of only 0.30.
- It produces 130 of the 144 PM10 hours above 254 µg/m³.
- It stops 2024-07-01, in validation. Site 1035 starts 2024-10-16, in test.
- County PM10 max by monitor period: ~56 → 44 → 25 → 36 µg/m³. That's a structural break in a model input whose scaler is fit on train.

**Negatives are valid data (EPA).**
- AQS notice, 28 Feb 2011: "report negative values (down to the -MDL) and not do a zero substitution"; zero substitution "introduces statistical bias".
- EPA note, 6 Oct 2016: lowest accepted values are SO2 −4.0 ppb, O3 −4 ppb, NO2 −5.0 ppb, CO −0.4 ppm. All Harris gas readings are within these limits.
- Clipping before or after the max gives the same county max (0 differing hours).
- For averages, average the raw values first, then clip.
- Clip before truncating, or SO2 −0.9 truncates to −1 and gives a negative AQI.

**Hidden problems the joint gap count missed:**
- **Stuck temperature sensor:** site 46 reads exactly 0.0 °F for 97 h (2024-09-20 15:00 → 09-24). It pulls the county mean down from 84.3 to 79.7 °F.
- **Single-monitor spikes** (max > 3× the second-highest monitor and AQI ≥ 101):
  - PM2.5: 72 hours, 48 of them at site 46. E.g. 318 µg/m³ on 2024-05-22 20:00 GMT with 29 and 30 in the neighbouring hours: likely a BAM artefact.
  - PM10: 309 hours.
- **Real events, unflagged:** New Year fireworks (PM2.5 554 on 2024-01-01, at many sites). CO 6.5 ppm on 2024-07-13, possibly generators after Beryl (unverified).
- **Order matters:** if monitors are aggregated before filling, a missing dominant monitor lowers the max. Example: CO 2024-09-23 gives 1.5, 0.27, 0.22, 0.6 without per-monitor filling, and 1.5, 1.2, 0.9, 0.6 with it. Filling first changes the max in 3.4 % of CO hours and 1.7 % of NO2 hours.
- **Interpolation error at a 3-hour gap** (fraction of each variable's std):

  | temp | pressure | RH | O3 | PM2.5 | NO2 | CO |
  |---:|---:|---:|---:|---:|---:|---:|
  | 0.06 | 0.07 | 0.12 | 0.18 | 0.19 | 0.32 | 0.34 |

  Wind direction: 12° error via sin/cos vs 19° interpolating degrees directly.
- **Method changes at site 1039 (2023):** PM2.5 170 → 738 → 638; PM10 239 → 639. Method 239 rows are kept; whether EPA's advisory also covers PM10 method 239 is unverified.
- **Qualifier flags:** Harris has none. Texas flags only PM2.5 (R* codes in about 10 counties). This reflects how the state agency (TCEQ) reports, not proof that nothing happened.
- **EPA revisions:** "Date of Last Change" goes up to 2025-04-24, so EPA revises rows. Record the download date.

**Seasonal shift across a 70/15/15 split** (validation starts 2024-05-26 22:00 GMT, test 2024-09-13 13:00 GMT):

| | Train | Validation | Test |
|---|---:|---:|---:|
| Mean AQI proxy | 70.6 | 74.1 | 71.4 |
| Hours ≥ Unhealthy | 3.5 % | 5.9 % | 3.6 % |
| O3 sets the AQI | 10.5 % | 15.8 % | 13.1 % |

- Validation is summer only (ozone season, plus Beryl).

### 3.8 Final 1.3 rules (approved by the student 2026-12-06, after validation)

1. **Max across monitors** per pollutant and hour (confirmed against EPA's official county AQI).
2. **Monitor changes:** mention as a limitation. **PM10 from site 1039 only** (the steady FEM monitor); site 46 is non-FRM, reports MDL −50, and stops 2024-07-01. **The table starts 2023-03-16**, when site 1039's PM10 begins (−10 % of hours).
3. **Gaps:**
   - Per monitor, **before** combining: exact-value runs ≥ 48 h (pollutants; zero runs kept) or ≥ 24 h (weather) → missing.
   - Then gaps ≤ 3 h with values on both sides → linear interpolation.
   - Then the same 3 h fill on the county series. Longer gaps break windows.
   - Wind direction is interpolated and averaged as sin/cos.
4. **Negatives stay** in the data (EPA: valid; zero substitution biases). PM2.5 below −MDL → missing. Clip to 0 only inside the AQI function, after averaging and before truncation.
5. **Single-monitor spikes → missing** when all three hold:
   - the reading is ≥ the lower edge of "Unhealthy for Sensitive Groups" (PM2.5 35.5, PM10 155, O3 0.071, NO2 101, SO2 76, CO 9.5);
   - it is > 3× the second-highest monitor that hour;
   - it is > 3× its own neighbouring hours.
   Multi-site events (fireworks) are kept.

### 3.9 The Harris hourly table (`src/data/build_county.py`)

Output: `data/interim/county_48_201_hourly.parquet`.
- **15,755 hours**, 2023-03-16 19:00 → 2025-01-01 05:00 GMT, continuous.
- **99.5 % complete** (all variables present), giving **15,175 complete 72-hour windows**.

**Removed by the rules:**
- 134 PM2.5 readings below −MDL.
- 13,610 PM10 readings from sites 46 and 1035.
- 97 stuck temperature hours (site 46, 0.0 °F).
- 12 PM2.5 spikes, e.g. 318 µg/m³ on 2024-05-22 → 29.5, between its neighbours 29.3 and 30.0.
- 1 SO2 spike: 94 ppb at site 1035, 2024-01-13 08:00 GMT. The next hour read 26.8, so this may have been a real plume. It's a judgement call; one hour.

**Kept:** the New Year 2024 fireworks peak (PM2.5 554).

**Still missing after filling:** PM10 78 h, SO2 62 h, pressure 52 h, CO 27 h, PM2.5 10 h. These are mostly Hurricane Beryl, 2024-07-08.

**Data dictionary:**

| Column | Source file | Parameter code | Unit | Aggregation across monitors |
|---|---|---|---|---|
| `hour` | derived | — | hours since 1970-01-01 GMT | — |
| `time_gmt` | Date GMT + Time GMT | — | timestamp (GMT), start of the hour | — |
| `time_local` | `time_gmt` − 6 h | — | Central Standard Time (no DST) | — |
| `pm25` | hourly_88101 | 88101 | µg/m³ | max (12 monitors) |
| `pm10` | hourly_81102 | 81102 | µg/m³ | site 1039 only |
| `o3` | hourly_44201 | 44201 | ppm | max (17) |
| `no2` | hourly_42602 | 42602 | ppb | max (14) |
| `so2` | hourly_42401 | 42401 | ppb | max (4) |
| `co` | hourly_42101 | 42101 | ppm | max (3) |
| `temp` | hourly_TEMP | 62101 | °F | mean (20) |
| `rh` | hourly_RH_DP | 62201 | % | mean (6) |
| `wind_speed` | hourly_WIND | 61103 | knots | mean (18) |
| `wind_sin`, `wind_cos` | hourly_WIND | 61104 | unit vector | mean of sin/cos (18), normalised |
| `wind_dir` | hourly_WIND | 61104 | degrees from north | angle of the mean vector |
| `pressure` | hourly_PRESS | 64101 | mbar | mean (4) |
| `complete` | derived | — | bool | all variables present that hour |

**Means over the table:** PM2.5 16.8 µg/m³, PM10 22.4, O3 0.036 ppm, NO2 21.5 ppb, SO2 0.43 ppb, CO 0.58 ppm, temp 74.1 °F, RH 72 %, wind 4.5 kn, pressure 1013.8 mbar.

**Student's 1.3 decisions (2026-12-05), as first proposed (superseded by 3.8):**
1. County value per pollutant = **max** across monitors.
2. Monitor changes: **mention as a limitation**, no correction.
3. Gaps: **linear interpolation up to 3 h**; longer gaps break windows.
4. Negatives: **set to 0**.

### 3.10 Phase 1.4: the AQI target (decided 2026-12-06)

Three options were evaluated by three independent agents with an identical protocol on the Harris hourly table. Baseline errors are on the test split (last 15 %, from 2024-09-24). Fidelity = daily max of the hourly target vs EPA's official `daily_aqi_by_county` for Harris.

| | (a) Raw hourly in tables | **(b) Rolling averages** | (c) NowCast |
|---|---|---|---|
| Mean / std / max | 69.9 / 30.5 / 955 | 68.4 / 20.4 / 216 (mean-of-maxes) | 68.1 / 25.3 / 687 |
| Lag-1 / lag-24 autocorrelation | 0.87 / 0.41 | 0.97 / 0.49 | 0.94 / 0.37 |
| Persistence MAE at h = 1 / 6 / 12 / 24 | 8.5 / 18.9 / 21.8 / 19.6 | 1.6 / 7.5 / 10.6 / 12.4 | 4.5 / 14.6 / 17.8 / 16.9 |
| Persistence category accuracy at h = 1 / 24 | 81 % / 67 % | 98 % / 90 % | 92 % / 76 % |
| Fidelity r / bias / same category | 0.75 / +41 / 44 % | **0.96 / +3.8 / 90 %** (max-of-means) | 0.79 / +25 / 63 % |
| PM2.5 dominant | 87 % | 91 % | 90 % |

**Decision: (b) rolling averages matching each pollutant's official averaging period.**
- **Periods:** PM2.5 and PM10 24 h (≥ 18 valid hours); O3 8 h (≥ 6), plus the 1-h O3 table when the hourly value ≥ 0.125 ppm (take the higher); CO 8 h (≥ 6); NO2 and SO2 1 h.
- **Order of operations: max-of-means.** Average **each monitor** over its window, then take the county max. This is EPA's order, and it reproduces the official daily AQI to MAE 0.83 (PM2.5-defined days) and 0.63 (ozone-defined days).
  - The reverse ("mean-of-maxes", averaging the hourly county max) adds +2.7 µg/m³ to PM2.5 (+6 AQI points) and +2.8 AQI points to O3. It changes the category in 13.6 % of hours.
- **Order within one pollutant:** average the raw values, then clip to 0, then truncate, then apply EPA's Equation 1 and round half up.
- **Missing-pollutant rule:** compute from the pollutants available, but only if both PM2.5 and O3 are present; otherwise the hour is missing. With mean-of-maxes this affects 38 hours.
- **Naming:** call it an "hourly AQI proxy". EPA publishes no rule for trailing windows evaluated every hour.
- **Consequence for evaluation:** the target's window overlaps the model's inputs. At h = 1, 23/24 of the PM window and 7/8 of the O3 window are already known. Short horizons are therefore nearly free (persistence MAE 1.6). The target is fully unseen only from h ≥ 8 (O3) and h ≥ 24 (PM). Judge model skill at h ≥ 8–24, which fits the hypothesis "larger advantage at longer horizons".

**Rejected:**
- **(a)** Wrong averaging period for 6 of 7 table columns; +41 bias; spiky (one hour at 955).
- **(c)** What AirNow and apps display hourly, so it matches the map idea. But the O3 NowCast (a PLS-regression replica) can't be verified against any official number, needs a 335-hour warm-up, and the daily values run +25 above the official AQI.

### 3.11 The target, built and verified (2026-12-06)

**Code:**
- `src/features/aqi.py`: sub-index (clip → truncate → Equation 1 → round half up), overall AQI, category.
- `tests/test_aqi.py`: 30 tests pass (EPA worked examples, every boundary, negatives, NaN, > 500).
- `src/data/build_county.py`: per-monitor trailing averages, then the county max → `pm25_24h`, `pm10_24h`, `o3_8h`, `co_8h`.
- `src/features/target.py` → `data/interim/county_48_201_aqi.parquet`.

**Target:** 15,755 hours.
- Mean 61.8, std 19.1, range 14–205.
- Missing in 38 hours: the 24-h warm-up (2023-03-16/17) and Hurricane Beryl (2024-07-08/09, 21 h).
- Categories: Good 16.1 %, Moderate 80.2 %, USG 2.9 %, Unhealthy 0.7 %.
- Dominant pollutant: PM2.5 90.4 %, O3 9.4 %, NO2 0.2 %. Ties go to PM2.5 (104 of 105 tied hours).

**Independent verification:**
- A separate exact-fraction implementation agrees on ~95k grid points and on all 15,755 rows. The truncation epsilon matters: without it, 1,289 sub-indices would be off by one because of floating-point noise.
- Rolling windows are confirmed trailing: shifting them ±1 h drops agreement from 100 % to 2 %.

**Match with EPA's official daily AQI for Harris** (655 days; daily PM2.5 = 24-h value at 23:00 local; daily O3 = max of 8-h windows starting 07–23 local):

| Days defined by | Days | MAE | Bias | Exact | Same category |
|---|---:|---:|---:|---:|---:|
| PM2.5 | 416 | 0.74 | −0.70 | 81 % | 98 % |
| Ozone | 205 | 0.07 | −0.04 | 99 % | 100 % |
| PM10 | 26 | 7.6 | −7.6 | 8 % | 96 % |
| **All** | **655** | **0.79** | **−0.76** | **84 %** | **99 %** |

- Our defining pollutant matches EPA's on 95 % of days.
- The PM10 shortfall is by design: we use only site 1039.
- The small PM2.5 shortfall comes from the 12 removed spikes. EPA keeps those readings. E.g. 2024-05-22: ours 73, official 94 (site 46 read 318 µg/m³ for one hour).

**Known small limitations:**
- The averages start at the table start, so the first 17 h of the PM2.5 average and 5 h of O3 are lost.
- 8-h O3 above 0.200 ppm continues the last table row; Harris maximum is 0.111.
- SO2 ≥ 305 ppb is capped at 200, because the 24-h SO2 rule isn't implemented; Harris maximum is 26.8.

### 3.12 Ready for modelling: numbers for Phase 2–3 (review 2026-12-06)

**Proposed split** (local dates; an example's whole 72-h window must lie in one split):

| Split | Dates | Hours | Valid windows |
|---|---|---:|---:|
| Train | 2023-03-16 → 2024-06-30 | 11,339 | 10,948 |
| Validation | 2024-07-01 → 2024-09-30 | 2,208 | 1,998 |
| Test | 2024-10-01 → 2024-12-31 | 2,208 | 2,085 |

- A plain 70/15/15 split would put the boundaries at 2024-06-18 and 2024-09-24.
- Validation is summer (ozone, Saharan dust, Beryl) and the hardest period: persistence MAE at h12 is 15.3, against 9.3 on test.
- Test is Q4, almost entirely PM2.5-driven.

**Candidate inputs (25):**
- 12 hourly columns: pm25, pm10, o3, no2, so2, co, temp, rh, wind_speed, pressure, wind_sin, wind_cos.
- 6 calendar columns: sin/cos of local hour, day of week, day of year.
- Past `aqi` and the 6 sub-indices.

Leave out `hour`, `wind_dir`, `aqi_category`, `dominant` and `complete`. No leaks were found.

Ridge ablation (validation MAE at h1 / h24):

| Inputs | h1 | h24 |
|---|---:|---:|
| Without past AQI | 7.79 | 12.23 |
| With past AQI | 2.47 | 12.03 |

**Baselines to beat** (test, MAE at h1 / h6 / h12 / h24):

| Model | h1 | h6 | h12 | h24 |
|---|---:|---:|---:|---:|
| Persistence | 1.36 | 6.29 | 9.28 | 12.21 |
| Same hour yesterday | 12.24 | 12.27 | 12.35 | 12.21 |
| Climatology (train mean) | 10.06 | 10.06 | 10.06 | 10.06 |
| Ridge on flattened windows | 2.18 | 5.12 | 6.73 | 9.18 |

- Ridge R² at h24: 0.14.
- Realistic LSTM target at h24: MAE ~8.5–9.5.

**Category accuracy pitfall:**
- Always guessing "Moderate" scores 82.7 % on test (77 % on validation).
- Persistence scores 74 % at h24; ridge scores 68 %, because 35 % of test targets lie at 45–55, right at the Good/Moderate edge.
- So report the majority-class number next to every model, plus balanced accuracy or a confusion matrix.

**PyTorch (CPU, 14 threads):**
- The train tensor is about 53 MB (10,948 × 48 × 25).
- Estimate: ~3–8 s per epoch for a 1-layer LSTM with hidden 64, so ~2–5 min per model.
- Suggested settings: hidden 64, 1 layer; Adam, lr 1e-3; batch 128; ≤ 100 epochs, patience 10; keep the best validation checkpoint; clip gradients at 1.0; MSE loss; fixed seed.
- Use a StandardScaler per feature, fitted on train only, and scale the target too.
- Optional: predict the change aqi(t+h) − aqi(t). Test h1 MAE improves from 2.18 to 1.49.

---

### 3.13 Baseline results (student's code, run 2026-12-08)

`python src/models/run_all.py --only baselines` with the student's `metrics.py` and `baselines.py`. Test set = 2,085 windows (Oct–Dec 2024); tables in `reports/tables/results_*.csv`.

| Test MAE (AQI points) | 1 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|
| Persistence | 1.364 | 6.293 | 9.282 | 12.211 |
| Climatology (per-horizon training mean) | 10.063 | 10.051 | 10.077 | 9.992 |
| Ridge (alpha 1, 1,200 flattened inputs) | 1.498 | 5.403 | 6.831 | 9.150 |

- "Always Moderate" category accuracy: 82.9 % on test, 77.3 % on validation. At 24 h, persistence (74.1 %) and ridge (70.0 %) score *below* it: category accuracy alone would rank a constant guess first.
- Persistence beats ridge only at 1 h; ridge wins from 6 h on.
- Climatology uses one training mean per horizon (`axis=0`, student's choice); the 24 means span 61.61–61.65, so it matches the single-mean version to within 0.01.

### 3.14 Recurrent model results (student's code, 5 seeds, run 2026-12-08)

`python src/models/run_all.py` with the student's `metrics.py`, `baselines.py`, `rnn.py` and `train.py` (`run_all.py` itself is AI-written plumbing). Tables: `reports/tables/results_test.csv`, `results_val.csv`, `results_seeds_test.csv`.

**Setup:**
- PyTorch. One class `Forecaster` (`src/models/rnn.py`) for `nn.RNN`, `nn.LSTM` and `nn.GRU`.
- 64 hidden units, 1 layer; a linear head on the last hidden state gives the 24 outputs.
- Adam, lr 1e-3, batch 128; MSE loss on standardised inputs and target (scaler fitted on train only); gradient clipping at 1.0.
- Early stopping: patience 10 on validation loss, max 100 epochs; best weights restored. Epochs used: RNN 13–19, LSTM 12–14, GRU 13–21.
- Each network trained 5 times, seeds 0–4, with `torch.manual_seed(seed)` set **before** the model is built. Recurrent metrics = average of the 5 runs' metrics.

**Why 5 seeds:**
- The first full run set the seed only inside training, not before building the first model. So the RNN's starting weights differed between processes (verified: two fresh processes gave different initial weights).
- One RNN run gave 24-h test MAE 9.49, another 8.84. The LSTM, built after a seed, gave 11.38 in that run but 8.73–9.18 across the seeded runs.
- Lesson: one run can't decide a 0.3-point comparison.

| Test MAE (AQI points) | 1 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|
| Persistence | 1.364 | 6.293 | 9.282 | 12.211 |
| Climatology | 10.063 | 10.051 | 10.077 | 9.992 |
| Ridge | 1.498 | 5.403 | 6.831 | 9.150 |
| RNN (mean of 5 seeds) | 3.157 | 5.607 | 6.890 | 9.384 |
| LSTM (mean of 5 seeds) | 4.043 | 5.187 | 6.423 | **8.835** |
| GRU (mean of 5 seeds) | 3.166 | 4.961 | 6.699 | 9.689 |

| 24-h test MAE | Seed 0 | Seed 1 | Seed 2 | Seed 3 | Seed 4 | Beats ridge (9.150) |
|---|---:|---:|---:|---:|---:|---|
| RNN | 10.27 | 9.55 | 9.09 | 8.73 | 9.28 | 2 of 5 (seeds 2, 3) |
| LSTM | 8.78 | 8.75 | 8.73 | 8.73 | 9.18 | 4 of 5 |
| GRU | 9.03 | 9.62 | 10.49 | 9.83 | 9.49 | 1 of 5 (seed 0) |

- Best model per test horizon (by mean MAE): persistence at 1–3 h, GRU at 4–8 h, LSTM at 9–24 h.

| Test, 24 h | R² | Category accuracy |
|---|---:|---:|
| Persistence | −0.604 | 74.1 % |
| Ridge | 0.121 | 70.0 % |
| RNN | 0.068 | 68.9 % |
| LSTM | 0.137 | 70.6 % |
| GRU | 0.028 | 65.6 % |
| "Always Moderate" | — | 82.9 % (validation 77.3 %) |

**Validation** (Jul–Sep 2024, summer), MAE at 24 h: RNN 11.21, LSTM 11.65, GRU 11.66, ridge 12.50, persistence 12.48, climatology 13.88.
- All three networks beat ridge in summer, by 7–10 %. On the autumn test quarter the margin is 3 % (LSTM vs ridge).

**Interpretation:**
- The proposal's hypothesis (LSTM/GRU beat the baselines, more so at long horizons) is supported on average, but narrowly at 24 h: LSTM 8.84 vs ridge 9.15 (3.4 % lower), within the seed spread.
- Gains over persistence grow with horizon: at 24 h the LSTM is 28 % below persistence.
- Short horizons are easy for every model, because the 24-h/8-h averages in the target overlap the inputs (section 3.10).
- Ridge is a strong baseline, consistent with Zeng et al. (AAAI 2023), who found a one-layer linear model beat transformer forecasters.

## 4. Decisions log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-05 | Join and window on GMT | 7 UTC offsets across sites; one clock |
| 2026-12-05 | Calendar features from local time | Daily pollution cycle follows local time |
| 2026-12-05 | Use 2023 + 2024 | One year gives too few seasons for train/val/test |
| 2026-12-05 | Drop PM2.5 method codes 236/238 | EPA advisory, 26 Aug 2024 |
| 2026-12-05 | Use resultant wind codes 61103/61104 | The only wind codes in EPA's hourly WIND file |
| 2026-12-05 | Forecast unit = one county, all 6 pollutants | 46–47 sites measure all 6 vs. 65–67 counties per year (63 in both years); holes filled by other sites (section 3.0) |
| 2026-12-05 | County value = max across monitors (default) | Mirrors EPA's county AQI (worst monitor); confirm in 1.3 |
| 2026-12-05 | Not statewide | No EPA state AQI; a state max tracks unrelated local events |
| 2026-12-05 | Sprint scope: hourly AQI proxy, one chronological split + early stopping; models persistence, linear, RNN, LSTM, GRU | Deadline: presentation Tue 2026-12-08 |
| 2026-12-05 | Pilot county: Harris, TX (Houston) | Rule: all 6 + weather ≥ 95 % jointly in both years; largest city in its state; most sites (section 3.5) |
| 2026-12-06 | 1.3 rules: max; PM10 from site 1039 only, start 2023-03-16; per-monitor cleaning and ≤ 3 h fill; negatives kept; spike rule | Four validation reviews (sections 3.7–3.8) |
| 2026-12-06 | AQI target: rolling averages per EPA averaging period, max-of-means | Matches official daily AQI within ~1 point; 3 options compared (section 3.10) |
| 2026-12-08 | Train each recurrent model with 5 seeds (0–4), seed set before building the model; report the average and the range | Decided by the student after the seeding bug was found: one run's result depended on unseeded starting weights; one run can't decide a 0.3-point comparison (section 3.14) |

## 5. Open questions (decide later)

- Negative readings: keep down to −MDL, drop below? (1.3)
- Qualifier flags (wildfire `IT`, fireworks `IH`, …): keep as real events or exclude? (1.3)
- Gap rule: fill ≤ 3 h, break windows at longer gaps? (1.3)
- AQI target: true EPA averaging / NowCast vs. the slides' hourly proxy. If proxy, call it an "hourly AQI proxy". Use the 2024 PM2.5 breakpoints (Good ends at 9.0). (1.4)
- Missing pollutants in an hour: how is the max computed? (1.4)
- Split dates: a plain 70/15/15 over 2023–2024 puts validation in ~late May–mid Sep 2024 and test in ~mid Sep–Dec 2024. Is that acceptable? (Phase 2)
- Future work: walk-forward validation over all seasons (validation here is summer only, test autumn only).
- Future work: regularisation and tuning of the networks (dropout, weight decay, hidden size).
- Future work: a per-hour-of-day climatology baseline.
- Future work: use all 48 hidden states instead of only the last.

## 6. References

- EPA AirData pre-generated files: https://aqs.epa.gov/aqsweb/airdata/download_files.html
- EPA AirData file format (column definitions; `Time Local` = start of sampling, local standard time): https://aqs.epa.gov/aqsweb/airdata/FileFormats.html
- EPA PM2.5 Data Advisory, 26 Aug 2024 (method codes 236/238 → 636/638)
- AQS qualifier codes: https://aqs.epa.gov/aqsweb/documents/codetables/qualifiers.html
- EPA AQI Technical Assistance Document, EPA-403/B-26-003 (May 2026; breakpoints identical to the 2024 edition EPA-454/B-24-002). Full tables, rules, NowCast, and test cases: [aqi-reference.md](aqi-reference.md)
- Zeng, A., Chen, M., Zhang, L., Xu, Q. "Are Transformers Effective for Time Series Forecasting?" AAAI 2023. A one-layer linear model (DLinear) beat several transformer forecasters on standard long-horizon benchmarks: context for ridge regression being a strong baseline here (section 3.14).
