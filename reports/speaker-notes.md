# Speaker notes — Forecasting Houston's Air Quality 24 Hours Ahead

One slide per section. **Bold** = the number to say out loud.

---

## 1 · Title
- I forecast the Air Quality Index for Harris County (Houston), for **each of the next 24 hours**, from the past **48 hours** of EPA pollutant and weather data.
- I compare recurrent neural networks (RNN, LSTM, GRU) with simple baselines.

## 2 · The task: 48 hours in, 24 forecasts out
- Each forecast is **24 numbers**, one per hour ahead.
- Inputs: **25 features** per hour: 6 pollutants, weather, calendar, past AQI and its sub-indices.
- Weather and calendar aren't in the AQI formula; they help *predict* it.
- Hypothesis from my proposal: LSTM and GRU beat the baselines, more so at longer horizons.

## 3 · From 111 million rows to one county
- The big-data part: **20 EPA files, 111 million rows**, every US monitor, 2023–2024.
- Scanned one file at a time, only the needed columns (one file loaded whole takes 3+ GB).
- **63 counties** measure all 6 pollutants in both years → Harris: **1.94 M rows**, **15,755 clean hours**, **15,031 training examples**.

## 4 · Why one county, and why Houston
- Only **47 sites** measure all six pollutants, but **65 counties** do when you combine their sites.
- County value = the highest monitor each hour: that's how EPA builds its county AQI.
- **8 counties** pass my 95 % coverage rule; Harris has the most sites (**20**) and is Texas's largest city.
- Rejected a statewide average: EPA has no state AQI, and a state max mixes unrelated air.

## 5 · Five cleaning rules
- Each rule was tested against the raw data before I locked it in.
- Two of my first ideas changed: I wanted negatives set to zero (EPA says keep them), and gaps must be filled per monitor *before* taking the max.
- Filling gaps ≤ 3 h raised usable windows from **49.7 % to 98.8 %**.
- Hurricane Beryl (July 2024) cut power to monitors for up to **62 hours**; those windows are dropped, not filled.

## 6 · The target matches EPA's official AQI
- I compared three target definitions. Rolling averages done the EPA way (average each monitor, then take the max) match EPA's official daily AQI:
- **0.79 points** average gap, **99 %** same category, **84 %** exactly equal.
- It's called a *proxy* because EPA says hourly data alone isn't an official AQI.
- **30 unit tests** check the AQI code against EPA's worked examples.

## 7 · Mostly a PM2.5 story
- **80 %** of hours are Moderate; PM2.5 sets the AQI **90 %** of the time; ozone takes over on summer afternoons.
- That's why category accuracy flatters every model: always guessing "Moderate" is right **83 %** of the time in the test period.

## 8 · Split by time, never shuffled
- Train: Mar 2023 – Jun 2024 · Validation: Jul–Sep 2024 (summer) · Test: Oct–Dec 2024.
- No shuffling: neighbouring hours are nearly identical, so shuffled folds would train on the future.
- Scaling is fitted on training data only.

## 9 · Six models
- Baselines: **persistence** (repeat the current AQI), **climatology** (the training average), **ridge regression** (all 1,200 input numbers → 24 outputs, L2 penalty).
- Networks: one PyTorch class; only the recurrent layer changes. LSTM has gates and a cell state; GRU is a lighter gated version; the plain RNN forgets quickly.
- Adam, early stopping (patience 10), gradient clipping. Each network trained **5 times** with different random starting weights; results averaged.

## 10 · Error by forecast horizon
- Error grows with the horizon for every model.
- **1–3 h ahead: persistence wins** (1.4 at 1 h): the target is a 24-h average, so 23 of its 24 hours are already known.
- **From 4 h on, a recurrent model is best:** GRU at 4–8 h, LSTM at 9–24 h.
- Each recurrent line is the average of 5 training runs.

## 11 · Results at a glance (2,085 test forecasts)
- At 24 h: LSTM **8.8**, ridge **9.1**, RNN 9.4, GRU 9.7, climatology 10.0, persistence **12.2**.
- Brackets show the range over the 5 seeds: the LSTM's is narrow (**8.7–9.2**).
- Category accuracy: compare with the **83 %** you get by always guessing Moderate.

## 12 · A recurrent model wins in both seasons
- Summer (validation): RNN **11.2** vs ridge **12.5**, about **10 % lower**.
- Autumn (test): LSTM **8.8** vs ridge **9.1**, about **3 % lower**. In autumn only the LSTM beats ridge on average (RNN 9.4, GRU 9.7).
- The networks gain most in summer, with its ozone episodes.
- Caveat: early stopping used the summer quarter, so summer isn't fully independent; walk-forward validation over all seasons is the proper next step.

## 13 · Where the models fall short
- Short horizons are easy for everyone because the target overlaps the inputs, so judge skill from about 4–8 h on.
- One split and no tuning: one autumn test quarter; one network setting (64 units, no dropout).
- The monitor network changes: sites start and stop, so the county max can shift without the air changing.
- One county, one proxy target: results may not transfer to other cities.

## 14 · How this project was built
- The course allows AI use with disclosure.
- **I wrote:** the first EPA exploration, every decision (county, cleaning, target, split), the metrics, baselines, the RNN/LSTM/GRU class and the PyTorch training loop.
- **AI (Claude) wrote:** data plumbing, validation reviews, skeleton files and hints, and the slide-deck draft.

## 15 · Conclusions
- **Hypothesis supported, narrowly:** at 24 h the LSTM averages **8.84** vs ridge **9.15** (3 % lower) and beats it in **4 of 5** training runs.
- The best learned model beats persistence from 4 h ahead; at 24 h the LSTM cuts persistence's error by **28 %**.
- **The seed matters:** the RNN's 24-h error ranged **8.7–10.3** across 5 runs, more than its gap to ridge. My first single run made the RNN look like it beat ridge; one run can't settle a 0.3-point difference.
- Ridge is a strong baseline. Zeng et al. (AAAI 2023) found a one-layer linear model beat transformer forecasters.
- Next: walk-forward validation, tuning, every county for an AQI map, NowCast target.

---

## Likely questions

- **Why did climatology get the best category accuracy (83 %)?** Its guess (~62) is always "Moderate", which is right 83 % of the time. That's why MAE is the main metric.
- **Why not shuffle / k-fold?** Neighbouring hours are nearly identical, so shuffling leaks the future into training.
- **Why does persistence win at 1 h?** The target is a 24-h average: 23 of the 24 hours are already in the input.
- **Why does ridge do so well?** The target is close to a weighted sum of recent hours, ridge sees all 48 hours directly, and its L2 penalty stops overfitting.
- **Why 5 seeds?** Starting weights are random. One RNN run gave 8.84, another 9.49: a bigger spread than the gap to ridge.
- **Why the max across monitors, not the average?** EPA's county AQI uses the highest monitor; I validated this against EPA's official Harris values.
- **Is this the real AQI?** A proxy: hourly data with EPA's averaging periods. It matches EPA's official daily AQI within 0.79 points.
