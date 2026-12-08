# Roadmap

Tick boxes as you go (`[ ]` → `[x]`). Work top to bottom; each step should work before you start the next.
Stuck? Use the stuck ladder in [notes.md](notes.md).

## Sprint plan (presentation: Tue 2026-12-08, online)

Sprint mode is on (see [CLAUDE.md](CLAUDE.md)). Tags: **[AI]** = the AI writes it and explains it, then quizzes you; **[You]** = you write or decide it.
Facts, numbers, and decisions go into [reports/working-report.md](reports/working-report.md).

| Day | Goal |
|---|---|
| Sat 12-05 | 1.1 done; all 20 files downloaded and verified; forecast unit = one county |
| Sun 12-06 | 1.2 → 1.4: pick the county, build the county-by-hour table, AQI target; Phase 2: windows + persistence baseline |
| Mon 12-07 | Windows + skeleton files [AI] → you fill the TODOs (persistence, metrics, linear, RNN/LSTM/GRU, training loop) → results table + plots → slide deck (.pptx). **Status:** done; the final run and the deck moved to Tue. |
| Tue 12-08 | Full run with 5 seeds per network; results tables + plots; deck draft generated from the results CSVs. Left: you review the deck → presentation. |

**Scope cuts (decided 2026-12-05):** one county instead of one site; hourly AQI proxy; one chronological split + early stopping (walk-forward CV → future work). Must-have models: persistence, linear regression, vanilla RNN, LSTM, GRU. Only if time allows: random forest, seq2seq, multi-county training.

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
- [x] Fix the GMT reasoning in the notebook. `Time Local` is local *standard* time, so it never shifts for daylight saving. The real reason to use GMT: sites span 7 time zones, and GMT puts them all on one clock.
- [x] Check "one instrument" directly: count unique `POC` values for the site. No duplicate hours doesn't prove it, because two instruments could cover different months.
- [x] Explain where 8,784 comes from in a markdown cell.
- [x] Restart the kernel and "Run All" to confirm the notebook works top to bottom.
- [x] Add `pyarrow` (Parquet files, faster CSV reading): `pip install -r requirements.txt` again.
- [x] Commit your work (`git add`, `git commit`).

### 1.2 Pick a pilot county
Why a county: requiring all six AQI pollutants leaves only 46 sites (2023) / 47 sites (2024) that measure all of them, but 67 / 65 counties have all six *somewhere* in the county (median 5 sites each); 63 have them in both years. Combining sites fills holes; this is the proposal's own mitigation ("add observations from nearby stations").

- [x] Download the other 19 files (5 pollutants + 4 weather files × 2023/2024, plus `hourly_88101_2023`). All 20 verified against EPA's listing (size, row count, header, parameter codes).
- [ ] **[You]** Note each file's URL and download date in a notebook markdown cell (values in the working report, section 1).
- [x] **[You]** Memory plan: one file at a time, `usecols`, `dtype`, summarise, `del`.
- [x] **[AI]** Loader `src/data/load.py`: reads one file with only the needed columns, GMT hour key, drops PM2.5 method codes **236/238** (EPA advisory).
- [x] **[AI]** Coverage `src/data/coverage.py` (run: `python src/data/coverage.py`, ~2.5 min, peak ~8 GB RAM) → `reports/tables/county_candidates.csv`, `county_thresholds.csv`, `units.csv`. Coverage is counted per monitor, per county, and *jointly* (hours where all six pollutants are present at once).
- [x] **[You]** Check `reports/tables/units.csv`: one unit per parameter (O3 and CO ppm, NO2 and SO2 ppb, PM µg/m³, temp °F, pressure mbar, wind knots).
- [x] **[You]** Write the county rule, e.g. "all 6 pollutants; joint coverage ≥ X % in both 2023 and 2024; temperature, RH, wind, pressure available in the county." Pick X from the threshold table.
- [x] **[You]** Pick the county: **Harris County, TX (Houston)**. Rule and reasons in the working report, section 3.5.

### 1.3 Build the county-by-hour table
Final rules: [working report 3.8](reports/working-report.md). Validated by four independent reviews (3.7).
- [x] **[AI]** `src/data/extract_county.py`: all Harris rows from the 20 files → `data/interim/county_48_201_raw.parquet` (1.94 M rows).
- [x] **[You]** Combine monitors: **max** (matches EPA's official Harris county AQI on 82 % of PM2.5 days).
- [x] **[You]** Combine weather stations: mean; wind direction as a sin/cos vector mean.
- [x] **[You]** Negatives stay (EPA: valid data); PM2.5 below −MDL → missing; clip to 0 only inside the AQI function. Harris has no qualifier flags.
- [x] **[You]** Gaps: per monitor, then county; fill ≤ 3 h by linear interpolation; stuck sensors and one-hour spikes → missing first.
- [x] **[You]** Level shifts: PM10 from site 1039 only, table starts 2023-03-16; other monitor changes → limitations section.
- [x] **[AI]** `src/data/build_county.py` → `data/interim/county_48_201_hourly.parquet`: 15,755 hours, 99.5 % complete, 15,175 complete 72-hour windows.
- [x] **[AI]** Data dictionary (working report 3.9).

### 1.4 AQI target
- [x] **[AI]** Reference sheet [reports/aqi-reference.md](reports/aqi-reference.md): EPA TAD breakpoints (May 2026 edition, same values as 2024), averaging periods, truncation, NowCast.
- [x] **[You]** Decide the target: **(b) rolling averages** per EPA averaging period (24 h PM, 8 h O3/CO, 1 h NO2/SO2), **per monitor first, then county max**. It's an "hourly AQI proxy". 2024 PM2.5 breakpoints. Compared against raw hourly and NowCast in working report 3.10.
- [x] **[You]** Missing-pollutant rule: use the pollutants available if PM2.5 and O3 are both present, otherwise the hour is missing.
- [x] **[AI]** AQI function in `src/features/aqi.py`; target in `src/features/target.py` (matches EPA's official daily AQI within 0.8 points, working report 3.11).
- [x] **[AI]** Tests in `tests/test_aqi.py` against EPA's worked examples (30 pass).

## Phase 2 — Windows, split, and the baselines

**[You] = skeleton file:** the AI writes function names, docstrings, shapes and a self-check (`python <file>` prints OK); you write the lines marked `# TODO`.

- [x] **[You]** Split dates (2026-12-07): **quarterly**. Train 2023-03-16 → 2024-06-30, validation 2024-07-01 → 2024-09-30, test 2024-10-01 → 2024-12-31 (local dates). An example's whole 72-hour window stays inside one split.
- [x] **[AI]** `src/features/windows.py`: calendar sin/cos from **local** time, 25 input features, windows (inputs t−47…t, targets t+1…t+24), split → `data/processed/windows.npz`.
- [x] **[You]** `src/evaluation/metrics.py`: MAE, RMSE, R² per horizon; AQI category accuracy.
- [x] **[You]** `src/models/baselines.py`: persistence, climatology, linear regression (ridge on flattened windows).
- [x] **[You]** Scaling in `src/models/train.py`: fit on training data only.
- [x] **Milestone:** persistence and ridge results tables in `reports/tables/` (via `src/models/run_all.py`).
- [ ] *(if time)* Random forest baseline on the same windows.

## Phase 3 — Recurrent models (PyTorch)

- [x] **[You]** Framework: **PyTorch** (installed, CPU).
- [x] **[You]** `src/models/rnn.py`: one model class for RNN / LSTM / GRU (recurrent layer + linear head → 24 outputs).
- [x] **[You]** `src/models/train.py`: training loop, validation loss, early stopping (patience 10), keep the best weights; gradient clipping.
- [x] **[AI]** `src/models/run_all.py`: trains RNN, LSTM, GRU; evaluates every model on the same test windows; writes tables and plots.
- [x] **Decision (2026-12-08): 5 seeds per network** (seeds 0–4), metrics averaged over seeds. One run's score depends on its random starting weights: the 24 h test MAE varies by seed (RNN 8.73–10.27, LSTM 8.73–9.18, GRU 9.02–10.49). `torch.manual_seed(seed)` is called *before* the model is built, so each run repeats. Full run ≈ 6 min on CPU; `--seeds 1` for a quick one.
- [ ] *(if time)* Seq2seq LSTM
- [ ] *(future work)* Walk-forward cross-validation for tuning.

## Phase 4 — Evaluation and slides

- [x] Evaluate every model once on the test period (`run_all.py`).
- [x] RMSE and MAE per horizon, R², AQI category accuracy next to the majority-class number ("always Moderate").
- [x] Plot of error vs. horizon in `reports/figures/` (`mae_by_horizon.png`, plus `training_curves.png`).
- [ ] Map of the chosen county and its monitors (for the slides).
- [ ] **[You]** Analyze where the models fail.
- [x] **[AI draft]** Slide deck `reports/presentation.pptx`, generated from the results CSVs by `reports/deck/build_deck.js` (pptxgenjs).
- [ ] **[You review]** Read every slide, check the numbers, disclose AI use.

## Optional extension
- [ ] Train the same model on several counties at once (the proposal's "across stations" idea).
- [ ] CNN–LSTM across many stations.
