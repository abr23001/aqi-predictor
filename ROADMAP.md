# Roadmap

Tick boxes as you go (`[ ]` → `[x]`). Work top to bottom; each step should work before you start the next.
Stuck? Use the stuck ladder in [notes.md](notes.md).

## Phase 0 — Setup

- [x] Create a virtual environment and install packages:
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
  If activation is blocked: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- [x] Start Jupyter (`jupyter notebook`) and check that `import pandas` works in a new notebook.

## Phase 1 — Data

### 1.1 Look at one file
- [x] Download the 2024 hourly PM2.5 file (parameter 88101) from EPA AirData "Pre-Generated Data Files". Put the zip in `data/raw/`.
- [x] Create a notebook in `notebooks/` and load it. Hint: `pd.read_csv` can read a `.zip` directly.
- [x] Answer in the notebook, in your own words:
  - [x] Which columns hold the site ID, the timestamp, and the measured value? (The site isn't one column.)
  - [x] Are timestamps local or GMT? Which should you use, and why?
  - [x] How many unique sites are there?
  - [x] For one site, how many of the 8,784 hours of 2024 have a reading?

### 1.1b Before moving on
- [ ] Fix the GMT reasoning in the notebook. `Time Local` is local *standard* time, so it never shifts for daylight saving. The real reason to use GMT: sites span 7 time zones, and GMT puts them all on one clock.
- [ ] Check "one instrument" directly: count unique `POC` values for the site. No duplicate hours doesn't prove it, because two instruments could cover different months.
- [ ] Explain where 8,784 comes from in a markdown cell.
- [ ] Restart the kernel and "Run All" to confirm the notebook works top to bottom.
- [ ] Add `pyarrow` (Parquet files, faster CSV reading): `pip install -r requirements.txt` again.
- [ ] Commit your work (`git add`, `git commit`).

### 1.2 Pick a pilot site
- [ ] **Memory plan:** process one file at a time. Load only the columns you need (`usecols`), read `Qualifier` as text (`dtype`), save a small summary, then `del` the DataFrame before the next file. Loading all ten files at once would need ~10 GB.
- [ ] Download the other pollutant files (81102, 44201, 42602, 42401, 42101) and weather files (TEMP, RH_DP, WIND, PRESS) for **2024 and 2023**, plus `hourly_88101_2023`. That's 20 files, ~0.8 GB zipped. Note each file's URL and download date in a markdown cell, because raw data isn't in git.
- [ ] Check that your pilot-site candidates have coverage in *both* years.
- [ ] PM2.5 only: drop Method Codes **236 and 238**. EPA's data advisory says these are uncorrected duplicates of 636/638 (113,846 rows across 30 sites in the 2024 file).
- [ ] Check `Units of Measure`: there should be one unit per parameter (O3 and CO ppm, NO2 and SO2 ppb, PM µg/m³, temp °F, pressure mbar, wind knots).
- [ ] Split the weather files by `Parameter Code`: WIND holds both speed (61103) and direction (61104), and RH_DP holds both RH (62201) and dew point (62103).
- [ ] Count observations by site, pollutant, and hour.
- [ ] Write down your pilot-site rule first, e.g. "PM2.5 and O3 required, ≥ X% hours each, weather available." Weather is often measured at a *different* site, so decide whether the nearest station is allowed.
- [ ] Choose one POC per site and parameter (e.g. the one with the most hours). 98 sites have more than one.
- [ ] Pick one pilot site.

### 1.3 Build the site-by-hour table
- [ ] Join pollutant and weather readings for the pilot site on **GMT** hour (code goes in `src/data/`).
- [ ] Decide what to do with negative readings (valid noise down to −MDL) and Qualifier flags (e.g. IT = wildfire, IH = fireworks). Look up codes in the AQS qualifier table.
- [ ] Decide how to handle short gaps vs. long outages and write the rule down. At site 1-55-10, a 3-hour fill limit covers 29 of 35 gaps.
- [ ] Write a data dictionary: column, source file, parameter code, unit.
- [ ] Save the cleaned table to `data/interim/` as Parquet.

### 1.4 AQI target
- [ ] Read the EPA AQI technical document (TAD): breakpoints, units, averaging periods, truncation rules. Use the **2024 PM2.5 breakpoints** ("Good" now ends at 9.0, not 12.0).
- [ ] Decide on true EPA averaging / NowCast or the slides' hourly proxy. EPA says hourly data alone isn't a valid AQI, so if you use the proxy, call it an "hourly AQI proxy" in the report.
- [ ] Decide the missing-pollutant rule: what is the hourly max if some pollutants are missing?
- [ ] Write the AQI function in `src/features/`.
- [ ] Test it in `tests/` against EPA's worked examples.

## Phase 2 — Windows, split, and the first baseline

- [ ] Add calendar features (hour, weekday, season) from **local** time. GMT hours would shift the daily cycle, e.g. at site 1-55-10 GMT 00:00 is 18:00 local.
- [ ] Encode wind direction as sin/cos, because 359° and 1° are neighbours.
- [ ] Pick chronological split dates using 2023 + 2024. Keep all 24 target hours of an example in the same split. Check which seasons land in validation and test. A plain 70/15/15 split of two years puts validation in roughly late May–mid Sep 2024 and test in mid Sep–Dec 2024, so write down whether that's acceptable or whether you'll adjust it.
- [ ] Fit scaling on training data only.
- [ ] Build windows: input hours t−47…t, targets t+1…t+24. Windows must stay within one site and must not span outages.
- [ ] **Milestone:** persistence forecast → 24-row validation table (horizon, count, MAE, RMSE) saved in `reports/tables/`.
- [ ] Linear regression baseline on the same windows.
- [ ] Random forest baseline on the same windows.

## Phase 3 — Recurrent models

- [ ] Choose PyTorch or TensorFlow; uncomment it in `requirements.txt` and install.
- [ ] Vanilla RNN
- [ ] LSTM
- [ ] GRU
- [ ] Seq2seq LSTM
- [ ] Walk-forward cross-validation for tuning; early stopping on validation loss.

## Phase 4 — Evaluation and write-up

- [ ] Evaluate every model once on the test period.
- [ ] RMSE and MAE per horizon, R², AQI category accuracy.
- [ ] Plots of error vs. horizon in `reports/figures/`.
- [ ] Analyze where the models fail.
- [ ] Final report and presentation.

## Optional extension
- [ ] CNN–LSTM across many stations.
