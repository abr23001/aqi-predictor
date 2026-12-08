# Reading guide: the AI-written code

Read in this order. It follows the data: raw zip → county coverage → Harris rows → Harris hourly table → AQI target → windows → every model's results.
For each file: read the docstring at the top first, then the functions in the order listed. Answer the check question before moving on. If you can answer it out loud, you can explain it in the presentation.

Tip: to see what a function does, call it in a notebook cell on a tiny example, e.g. `fill_short_gaps(pd.Series([1, None, None, 4]))`. Import with `sys.path.insert(0, "../src/data")`, then `from build_county import fill_short_gaps`.

| # | File | Lines | Read closely | Skim |
|---|---|---:|---|---|
| 1 | [src/data/load.py](../src/data/load.py) | ~40 | `load_hourly` | constants at the top |
| 2 | [src/data/coverage.py](../src/data/coverage.py) | ~160 | `scan_file`, `joint_coverage` | `candidates`, `thresholds`, `main` |
| 3 | [src/data/extract_county.py](../src/data/extract_county.py) | ~50 | `extract` | `main` |
| 4 | [src/data/build_county.py](../src/data/build_county.py) | ~200 | the docstring's 5 rules, `fill_short_gaps`, `drop_stuck`, `find_spikes`, `county_pollutant`, `county_rolling_max`, `county_wind_direction` | `monitor_table`, `main` |
| 5 | [src/features/aqi.py](../src/features/aqi.py) | ~100 | `BREAKPOINTS`, `truncate`, `sub_index` (line by line) | `category`, `_like` |
| 6 | [tests/test_aqi.py](../tests/test_aqi.py) | ~110 | read it next to `aqi.py`; run `python -m pytest tests -q` | — |
| 7 | [src/features/target.py](../src/features/target.py) | ~70 | `add_target` | `main` |
| 8 | [src/features/windows.py](../src/features/windows.py) | ~100 | `add_calendar`, `make_windows` | `label_splits`, `main` |
| 9 | [src/models/run_all.py](../src/models/run_all.py) | ~175 | the docstring (outputs, seeds), `run_recurrent` (the seed loop), the seed averaging in `write_outputs` | `run_baselines`, the plots, `main` |

`run_all.py` trains RNN, LSTM and GRU once per seed (default 5: seeds 0–4; `--seeds 1` for a quick run). For each seed it calls `torch.manual_seed(seed)`, *then* builds the `Forecaster`, trains it, and saves `models/{rnn,lstm,gru}_seed{s}.pt`. The metrics are computed per seed and averaged. Outputs: `reports/tables/results_{val,test}.csv` (seed mean), `results_seeds_{val,test}.csv` (one row per seed and horizon), `results_summary.csv` (test, h = 1, 6, 12, 24), `reports/figures/mae_by_horizon.png`, `training_curves.png`. Full run ≈ 6 min on CPU.

Your own files, all done (self-checks pass): `src/evaluation/metrics.py`, `src/models/baselines.py`, `src/models/rnn.py`, `src/models/train.py`. `run_all.py` imports them, so read them next to it.

## Check questions

1. **load.py:** Why are `Date GMT` and `Time GMT` turned into one integer `hour`? Why does PM2.5 drop method codes 236/238?
2. **coverage.py:** What is a "county-hour set"? Why is joint coverage (all 6 pollutants in the same hour) lower than each pollutant's own coverage?
3. **extract_county.py:** Why extract Harris once into a small file instead of reading the 20 zips every time?
4. **build_county.py:**
   - In `fill_short_gaps`, what do `run_len` and `inside` stop it from filling?
   - Why is filling done per monitor *before* the max?
   - Which three conditions make a reading a spike, and why do the New Year fireworks survive?
   - Why is wind direction averaged as sin/cos?
   - What does `min_periods` do in `county_rolling_max`, and why average per monitor *before* the max?
5. **aqi.py:**
   - Walk through `sub_index(35.9, "pm25_24h")` by hand: clip → truncate → which row → Equation 1 → round. You should get 102.
   - Why the `1e-9` in `truncate`?
6. **test_aqi.py:** Pick one test that would fail if truncation were replaced by rounding.
7. **target.py:** Why is ozone's index the max of the 8-hour and 1-hour ones? When is the AQI left missing?
8. **windows.py:**
   - Why are the calendar features sin/cos pairs, and why from *local* time?
   - `make_windows` checks `stretch == stretch[0]`. What would leak if a 72-hour window could cross from validation into test?
9. **run_all.py:**
   - Why must `torch.manual_seed(seed)` be called *before* `Forecaster(...)` is built? (Hint: what draws random numbers when the model is created? The bug before this fix: the first model's starting weights changed every run.)
   - Why report the mean over 5 seeds instead of the best seed's test score?
   - Why is `fit_scaler` given only the training windows?

## Where the numbers and decisions are

The reasons behind every rule in this code are in [working-report.md](working-report.md), sections 3.5–3.12; results in 3.13–3.14.
