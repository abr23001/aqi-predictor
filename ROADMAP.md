# Roadmap

Tick boxes as you go (`[ ]` → `[x]`). Work top to bottom; each step should work before you start the next.
Stuck? Use the stuck ladder in [notes.md](notes.md).

## Phase 0 — Setup

- [ ] Create a virtual environment and install packages:
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
  If activation is blocked: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- [ ] Start Jupyter (`jupyter notebook`) and check that `import pandas` works in a new notebook.

## Phase 1 — Data

### 1.1 Look at one file
- [ ] Download the 2024 hourly PM2.5 file (parameter 88101) from EPA AirData "Pre-Generated Data Files". Put the zip in `data/raw/`.
- [ ] Create a notebook in `notebooks/` and load it. Hint: `pd.read_csv` can read a `.zip` directly.
- [ ] Answer in the notebook, in your own words:
  - [ ] Which columns hold the site ID, the timestamp, and the measured value? (The site isn't one column.)
  - [ ] Are timestamps local or GMT? Which should you use, and why?
  - [ ] How many unique sites are there?
  - [ ] For one site, how many of the 8,784 hours of 2024 have a reading?

### 1.2 Pick a pilot site
- [ ] Download the other pollutant files (81102, 44201, 42602, 42401, 42101) and weather files (TEMP, RH_DP, WIND, PRESS).
- [ ] Count observations by site, pollutant, and hour.
- [ ] Find sites where pollutant and weather series overlap well. Pick one pilot site.

### 1.3 Build the site-by-hour table
- [ ] Join pollutant and weather readings for the pilot site by hour (code goes in `src/data/`).
- [ ] Decide how to handle short gaps vs. long outages. Write the rule down.
- [ ] Save the cleaned table to `data/interim/`.

### 1.4 AQI target
- [ ] Read the EPA AQI technical document: breakpoints, units, averaging periods.
- [ ] Decide: true EPA averaging or the slides' hourly proxy? Document the choice.
- [ ] Write the AQI function in `src/features/`.
- [ ] Test it in `tests/` against EPA's worked examples.

## Phase 2 — Windows, split, and the first baseline

- [ ] Add calendar features (hour, weekday, season).
- [ ] Pick chronological split dates (70 / 15 / 15). Keep all 24 target hours of an example in the same split.
- [ ] Fit scaling on training data only.
- [ ] Build windows: input hours t−47…t, targets t+1…t+24.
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
