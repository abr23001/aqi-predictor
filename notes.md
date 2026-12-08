# Learning log

## The stuck ladder

No timer. When stuck, climb these steps in order. Each one is an action, not waiting.
You're allowed to ask for help as soon as you've done all four.

1. **Read it.** Copy the last line of the error (or describe the wrong output) into the log below, then rewrite it in your own words.
2. **Look at the data.** Print the `type`, `.shape`, `.dtypes`, or `.head()` of the variable the error mentions. Is it what you expected?
3. **Look it up.** Open the docs page for the function that failed. Read its parameters and one example.
4. **Write the question.** Fill in: "I'm trying to ___. I expected ___. Instead I got ___. I already checked ___."

Often step 4 answers itself. If it doesn't, paste that question to the AI.

## Log

Template, one entry per problem:

```
### YYYY-MM-DD — short title
- Trying to:
- What broke:
- In my own words:
- What I checked (ladder steps):
- Fix:
- What I learned:
```

### 2026-12-05 — File path to the zip in the notebook
- Trying to: load the EPA zip into my notebook with `pd.read_csv`.
- What broke: `FileNotFoundError: No such file or directory: '/data/raw/daily_88101_2024.zip'`
- In my own words: Python looked in the wrong folder. A path starting with `/` begins at the root of the C: drive, not at my project.
- What I checked (ladder steps): searched how paths work, found `.` and `..`.
- Fix: `../data/raw/...` (go up one folder from `notebooks/`, then down into `data/raw/`).
- What I learned: relative paths. A notebook's working directory is the folder the notebook is in, and `..` means one folder up. A leading `/` makes the path absolute.

### 2026-12-05 — Downloaded the daily file instead of the hourly one
- Trying to: get the 2024 PM2.5 data.
- What broke: nothing crashed, but the file was `daily_88101_2024.zip` (one average per site per day).
- In my own words: the project forecasts hour by hour, so daily averages are useless for it.
- What I checked (ladder steps): compared the file name with the ROADMAP.
- Fix: downloaded `hourly_88101_2024.zip` from the hourly table on the EPA page (much bigger: ~66 MB vs 8 MB).
- What I learned: check file names and sizes against what the task needs. The wrong file can load without any error.

### 2026-12-05 — The site ID is three columns
- Trying to: find which column identifies a monitoring site.
- What broke: I thought `Site Num` alone was the site ID.
- In my own words: `Site Num` repeats in different counties and states, so site 10 in Alabama is not site 10 in Texas.
- What I checked (ladder steps): read the column list from `df.info()`.
- Fix: site ID = `State Code` + `County Code` + `Site Num`. `df[[...three columns...]].drop_duplicates()` gives **925 sites**.
- What I learned: a "unique ID" can be a combination of columns. `drop_duplicates()` on several columns counts unique combinations. Also, each row of that result is a site, not an hour.

### 2026-12-05 — NameError: siteId is not defined
- Trying to: look at one row of `siteId`.
- What broke: `NameError: name 'siteId' is not defined`, even though I could see the table under the cell.
- In my own words: the variable never existed in memory. The table on screen was old output from before I added `siteId =`.
- What I checked (ladder steps): the cell's execution number was empty `[ ]`.
- Fix: re-ran the cell (`Shift+Enter`), then added `siteId` as the last line to display it.
- What I learned:
  - An assignment (`x = ...`) prints nothing. A cell only displays its last line's value.
  - Output on screen is not the same as what's in memory. An empty `[ ]` means the cell hasn't run in this session.
  - After a kernel restart, re-run from the top ("Run All").

### 2026-12-05 — .loc vs .iloc
- Trying to: pick one site from `siteId`.
- What broke: `siteId.loc[67]` would fail, because there is no row *labelled* 67.
- In my own words: after `drop_duplicates()` the rows keep their old labels from `df` (0, 7632, 16130, ...).
- What I checked (ladder steps): looked at the left-hand numbers in the output and read about `.loc` and `.iloc`.
- Fix: `siteId.loc[24498]` (a real label), or `.iloc[n]` to pick by position.
- What I learned: `.loc` finds rows by label/index, and `.iloc` finds them by integer position. After filtering, these two no longer match.

### 2026-12-05 — Why GMT? (It's not daylight saving)
- Trying to: explain why I use GMT instead of local time.
- What broke: my notebook said "GMT due to daylight savings", but EPA's `Time Local` is local *standard* time and never shifts for DST. Site 1-55-10's GMT dates also run from 2024-01-01 06:00 to 2025-01-01 05:00.
- In my own words: usa has many time zones so using GMT centralizes time. 
- What I checked (ladder steps): checked my math, 
- Fix: GMT is still the right choice, because the 925 sites span 7 time zones and GMT puts them all on one clock. Files are split by *local* year, and Alabama is GMT−6, so local midnight on 1 Jan is 06:00 GMT. Calendar features (hour of day, weekday) should use local time.
- What I learned: 366 days is 8784 hours

### 2026-12-08 — Metrics per horizon (metrics.py)
- Trying to: write MAE, RMSE, R² and category accuracy so each returns one number per forecast horizon, shape (24,).
- What broke: RMSE squared the *average* error and collapsed all horizons into one number; R² returned a (2, 2) grid but still passed the self-check by luck (with only 2 rows, the per-cell values happened to equal the right answers); category accuracy called `category()` with two arrays, then returned nothing (`'NoneType'` error).
- In my own words:
- What I checked (ladder steps): 
- Fix: square each error first, then `.mean(axis=0)`; for R², sum both `ss_res` and `ss_tot` down each column (`.sum(axis=0)`), subtracting the column *mean* inside `ss_tot`; call `category()` once per array, compare with `==`, reshape, `.mean(axis=0)`, and `return` it. Verified against scikit-learn on random data.
- What I learned:

### 2026-12-08 — Baselines (baselines.py)
- Trying to: write persistence, climatology and ridge regression on the flattened 48 × 25 windows.
- What broke: `TypeError: Expected an estimator instance (StandardScaler()), got estimator class instead`; then `predict_linear` passed the 3-D `X` instead of the flattened rows.
- In my own words:
- What I checked (ladder steps):
- Fix: `StandardScaler()` with brackets builds an object (the class alone is only the blueprint); predict on `flat`, the same shape the model was fitted on. Climatology kept `y_train.mean(axis=0)`: one training mean per horizon (61.61–61.65), practically the same as one overall mean.
- What I learned:

### 2026-12-08 — Training loop and early stopping (train.py)
- Trying to: scale the inputs, write the PyTorch training loop, measure the validation loss each epoch, and stop early.
- What broke: `scale` returned `X.mean = 0, X.std = 1` (SyntaxError: it described the goal, not the operation); `np.where(std > 0, 1, 0)` replaced the stds with 1s and 0s; the validation block first tried `(X_val, y_val).item()` (a tuple), then copied the whole training loop, so it would have trained on the validation data; early stopping first never updated `best_loss`, then broke on the first bad epoch (patience 1).
- In my own words:
- What I checked (ladder steps):
- Fix: `(X - mean) / std`; `np.where(std > 0, std, 1)`; validation = forward pass + `loss_fn(...).item()` only, no backward or step; `best_loss` and `bad_epochs = 0` on improvement, `break` only when `bad_epochs >= patience`. The self-check can't test early stopping (its loss improves every epoch), so check the epoch counts in the real run.
- What I learned:
