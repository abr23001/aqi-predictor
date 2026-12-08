# AQI Prediction using RNN

Forecast the Air Quality Index of one US county for each of the next 24 hours from the past 48 hours of EPA pollutant and weather readings, comparing classical baselines with RNN, LSTM, GRU, and seq2seq models.

## Changes since the proposal (2026-12-05)

The proposal below is kept as presented. Changes, with reasons in [reports/working-report.md](reports/working-report.md):

- **Forecast unit: one county**, not one site. Only 46–47 sites measure all six AQI pollutants, versus 65–67 counties (63 in both 2023 and 2024). Each pollutant's hourly county value is the max across the county's monitors (EPA's county convention). This is the proposal's "add observations from nearby stations" mitigation.
- **Data: 2023 + 2024** (20 hourly files, 111 M rows, 0.87 GB zipped), so train, validation, and test cover more seasons.
- **Target: an hourly AQI proxy.** EPA's official AQI uses multi-hour averages.
- **Sprint scope** for the presentation on 2026-12-08:
  - one chronological split with early stopping; walk-forward CV becomes future work;
  - must-have models: persistence, linear regression, RNN, LSTM, GRU;
  - random forest and seq2seq only if time allows.
- **Split: whole quarters** instead of 70/15/15: train 2023-03-16 → 2024-06-30, validation Jul–Sep 2024, test Oct–Dec 2024.
- **Each network is trained with 5 seeds** (0–4) and its metrics are averaged. A single run's score depends on its random starting weights.

## Results (test, Oct–Dec 2024)

Harris County, TX; 2,085 test windows; MAE in AQI points; RNN/LSTM/GRU = mean of 5 seeds (range in brackets).

| Model | MAE at 24 h ahead |
|---|---:|
| Persistence | 12.21 |
| Climatology | 9.99 |
| Linear (ridge) | 9.15 |
| Vanilla RNN | 9.38 (8.73–10.27) |
| **LSTM** | **8.84** (8.73–9.18) |
| GRU | 9.69 (9.02–10.49) |

- Best per horizon: persistence at 1–3 h, GRU at 4–8 h, LSTM at 9–24 h.
- LSTM beats ridge at 24 h in 4 of 5 seeds. In summer validation (Jul–Sep) all three networks beat ridge at 24 h (11.2–11.7 vs 12.5).
- The hypothesis (recurrent models beat the baselines, more so at long horizons) is supported on average, narrowly at 24 h.
- Full tables: [reports/tables/](reports/tables/); plots: [reports/figures/](reports/figures/); slides: `reports/presentation.pptx`.

## Start here

**Follow [ROADMAP.md](ROADMAP.md)** — the step-by-step checklist, from setup to final report.

| File | What it's for |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Step-by-step tasks with checkboxes |
| [notes.md](notes.md) | Learning log + the "stuck ladder" to use when something breaks |
| [CLAUDE.md](CLAUDE.md) | Rules for AI help: tutor, not coder (sprint mode until 2026-12-08) |
| [reports/working-report.md](reports/working-report.md) | Every fact, number, and decision, for the final report |
| [requirements.txt](requirements.txt) | Python packages |

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## How to reproduce

Put the 20 EPA AirData hourly zips (2023 + 2024) in `data/raw/`, then run from the project root:

```powershell
python -m pytest tests -q              # AQI formula vs. EPA worked examples
python src/data/extract_county.py      # Harris rows from the 20 zips -> data/interim/
python src/data/build_county.py        # county-by-hour table
python src/features/target.py          # hourly AQI proxy (target)
python src/features/windows.py         # 48 -> 24 windows + split -> data/processed/windows.npz
python src/models/run_all.py           # all models, 5 seeds each (~6 min on CPU) -> reports/tables, reports/figures
```

`run_all.py` options: `--only baselines`, `--models rnn,lstm,gru`, `--epochs N`, `--seeds 1` (quick run).
The slide deck is rebuilt from the results CSVs with `node reports/deck/build_deck.js . reports/presentation.pptx` (needs `pptxgenjs`).

## Project structure

```
data/
  raw/          EPA files as downloaded (never edited, not in git)
  interim/      cleaned, joined site-by-hour tables
  processed/    scaled 48-in/24-out windows, split into train/val/test
notebooks/      exploration
src/
  data/         download, load, join pollutant + weather files
  features/     AQI calculation, calendar features, scaling, windowing
  models/       persistence, linear/random forest, RNN/LSTM/GRU, seq2seq
  evaluation/   per-horizon MAE/RMSE, R², category accuracy
models/         saved trained models (not in git)
reports/
  figures/      plots for the report
  tables/       results tables
tests/          checks, e.g. AQI formula vs. EPA examples
```

---

# Project proposal

Project proposal · Abdullah Rashid · CSE 4502 Big Data Analytics

1. Forecasting task

Use the past 48 hours of pollutant and weather readings, together with calendar features, to predict the Air Quality Index (AQI) for each of the next 24 hours. Each forecast contains 24 numeric predictions, one for each hour ahead.

2. Why this project

Data scale and access. The EPA publishes free hourly readings from monitoring stations across the United States. Combining stations and years makes this a big-data project.

Connection to the course. Hourly readings form an ordered sequence. The project compares vanilla recurrent neural networks (RNNs), long short-term memory (LSTM) networks, gated recurrent units (GRUs), and a sequence-to-sequence model.

Measurable outcome. A numeric target allows comparison against simple baselines using standard error metrics.

3. Data and preprocessing

Download the pre-generated hourly files from EPA AirData. Join pollutant and weather observations by monitoring site and hour.

Feature group

Variables

Source

Pollutants

PM2.5, PM10, ozone (O3), nitrogen dioxide (NO2), sulfur dioxide (SO2), carbon monoxide (CO)

EPA AQS hourly files, respectively 88101, 81102, 44201, 42602, 42401, 42101

Weather

Temperature, dew point, wind, pressure

EPA AQS hourly files TEMP, RH_DP, WIND, PRESS

Calendar

Hour of day, weekday, season

Derived from timestamps

Forecast target

AQI for each of the next 24 hours

Derived from pollutant concentrations using the proposal’s formula below

Estimated scale. The proposal estimates about 54 million rows and 0.4 GB compressed across the ten 2024 hourly files. The files take several times more space after extraction, and adding years increases the volume. If the chosen EPA sites have insufficient coverage, the proposed backup is the UCI Beijing Multi-Site dataset (2013–2017).

Target calculation shown in the slides

For each pollutant p, locate its concentration between two breakpoints and interpolate the index within that interval.

$$
I_p = \frac{I_{Hi}-I_{Lo}}{BP_{Hi}-BP_{Lo}}(C_p-BP_{Lo})+I_{Lo}
$$

The slides use the hourly pollutant reading for the concentration, Cₚ.

BPₗₒ and BPₕᵢ are the lower and upper concentration breakpoints. The corresponding lower and upper index values come from the EPA table for that pollutant.

The proposal takes the maximum of the six pollutant indices as that hour’s target. Weather and calendar features serve as additional model inputs.

Preprocessing plan

Step

Action

Clean

Fill short gaps and drop outages.

Scale

Fit normalization on the training data and apply it to subsequent periods.

Window

Use 48 consecutive input hours and the following 24 hours of target values.

Split

Assign the oldest 70% to training, the next 15% to validation, and the most recent 15% to the final test. Preserve time order.

4. Models and evaluation

Model

Role

Persistence

Repeat the last observed AQI for all 24 forecast hours. Air quality often changes slowly, making this the first baseline to beat, especially at short horizons.

Linear regression and random forest

Classical baselines for comparison with the recurrent models.

Vanilla RNN, LSTM, and GRU

Read the 48-hour history with a recurrent layer. A dense output layer maps the hidden state to 24 hourly forecasts.

Sequence-to-sequence LSTM

One LSTM encodes the history. A second LSTM decodes the forecast one hour at a time.

Hypothesis. LSTM and GRU models will outperform the baselines, with a larger advantage at longer forecast horizons.

Evaluation measure

What it answers

RMSE and MAE per horizon

How large are errors 1 hour ahead, 2 hours ahead, and so on through hour 24?

R² on the test period

How much of the variation in observed values does the model explain?

AQI category accuracy

How often does the forecast land in the same EPA category as the observation? This evaluates the band people use to interpret air quality.

Validation. Tune hyperparameters using walk-forward cross-validation. Each fold trains on earlier observations and validates on the period immediately afterward. Stop training when validation loss stops improving. Evaluate once on the final test period.

Why avoid ordinary five-fold and leave-one-out validation? These methods can train on observations later than the hour being tested, even without shuffling. Neighboring hours can be nearly identical, which can inflate performance. Leave-one-out also requires retraining once per observation, making it impractical at this scale.

5. Plan and expected outcomes

Phase

Work

1. Data

Collect, clean, and explore the readings.

2. Baselines

Run persistence, linear regression, and random forest to establish scores before training the RNNs.

3. Recurrent models

Train and tune the vanilla RNN, LSTM, GRU, and seq2seq LSTM.

4. Evaluation

Compare performance by horizon, analyze where the models fail, and write up the findings.

Deliverables

Trained models and reproducible code.

An accuracy comparison across forecast horizons.

A final report and presentation explaining whether recurrent models improve on classical forecasts a day ahead and where errors remain.

Risk

Proposed mitigation

Missing sensor readings

Impute gaps and add observations from nearby stations.

Overfitting

Use dropout and early stopping.

Limited compute

Use a smaller LSTM or shorter input windows.

Possible extension. Train a CNN–LSTM hybrid across many monitoring stations. A one-dimensional convolutional layer learns short-term patterns before passing its output to the LSTM. Training across stations makes fuller use of the dataset.

Suggested first milestone

Build one end-to-end persistence forecast on a small slice of the data. The following checklist adds implementation guidance to the proposal.

Start with the 2024 files. Count available observations by site, pollutant, and hour before choosing a pilot site. Check which weather and pollutant series actually overlap.

Define the target before calculating labels. Confirm pollutant units, required averaging periods, breakpoints, and missing-pollutant handling against EPA guidance. If you use the slides’ direct hourly calculation, document it as a project-specific AQI proxy.

Pick chronological split dates before fitting preprocessing. Keep all 24 target hours of each example within the same split, and keep each window within one site.

For a forecast issued at hour t, use hours t−47 through t as input. Predict the value at t for every hour from t+1 through t+24. Compare those guesses with the observed targets.

Produce a 24-row validation table with forecast horizon, number of evaluated forecasts, MAE, and RMSE. Use the same forecast windows when comparing the other models.

Original speaker notes

Slide 1

Introduce the idea in one line: use past pollutant and weather readings to forecast the Air Quality Index for the hours ahead, using recurrent neural networks.

Slide 2

About one minute. The task: use past pollutant and weather readings to predict the AQI for the next 24 hours. Three reasons it’s a strong project: the data is public and large, it matches the sequence models from class, and results are easy to measure against simple baselines.

Slide 3

About one minute. All inputs come from one public source: EPA’s Air Quality System pre-generated hourly files, which cover every U.S. monitor, pollutants and weather alike, joined by site and hour. For scale: the ten 2024 hourly files we use hold about 54 million rows and about 0.4 GB zipped, and several years multiply that; it is several times larger unzipped. If the EPA data proves too patchy at the chosen sites, the backup is the UCI Beijing dataset. The formula connects the data to the target: C is each hourly reading from the six pollutant files; the breakpoints and index values come from EPA’s published table for that pollutant. We compute an index for each of the six pollutants, and the highest one is that hour’s AQI, which is what the model predicts. Weather and calendar features don’t enter the formula; they’re extra inputs that help the model forecast it. Then the four steps: clean, scale, window, split. Stress the chronological split: shuffling would leak future readings into training.

Slide 4

The model reads a 48-hour window, passes it through a recurrent layer and a dense head, and outputs the next 24 hourly AQI values. The seq2seq variant uses one LSTM to encode the window and a second to decode the forecast hour by hour. Persistence is the baseline to beat: air quality changes slowly, so “same as last hour” is hard to improve on at short horizons. Validation respects time: train on the oldest 70%, validate on the next 15%, and test once on the most recent 15%. Hyperparameters are tuned with walk-forward cross-validation, where each fold trains on the past and validates on the period right after it, and training stops early when validation loss stops improving. We avoid 5-fold and leave-one-out because they shuffle the data: the model would train on hours after the test hour, and since neighbouring hours are nearly identical, the scores would be inflated. Leave-one-out would also mean retraining once per row, which is far too slow at this data size. Category accuracy checks whether the forecast lands in the right EPA band, which is what the public acts on.

Slide 5

Four phases. Baselines come before the RNNs so there is a number to beat early on. If there’s time for more complexity, the extension combines two things from class: a 1D CNN layer that learns short-term patterns, feeding an LSTM, and training across many monitoring stations at once, which also makes fuller use of the big dataset. Close by restating the goal: a model that forecasts AQI a day ahead more accurately than classical methods, and a clear picture of where it still fails.

