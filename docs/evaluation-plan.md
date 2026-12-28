# Forecast Evaluation Plan

## Forecast task

Predict daily unit sales for each item-store pair over the next
28 days. Observed sales are our target, not confirmed unconstrained
customer demand.

## Initial primary metric: WAPE

WAPE (%) = 100 × sum(abs(forecast - actual)) / sum(actual)

Calculate errors at the item-store-day level before summing.
Lower is better. High-volume series have more influence.

If total actual sales are zero, report WAPE as undefined.
Report MAE and total forecast units for that group instead.

WAPE is an initial project choice, not the official M5 competition
metric. The [Phase 2 findings](phase-2.md) support using WAPE alongside
segment results because fast movers contribute 63.8% of training units.

## Supporting metrics

### MAE

MAE = mean(abs(forecast - actual))

This measures average absolute error in units per item-store-day.
Lower is better.

### Signed bias percentage

Bias (%) = 100 × sum(forecast - actual) / sum(actual)

Positive means overall overforecasting.
Negative means overall underforecasting.
Zero means no net bias, but individual errors may cancel out.

If total actual sales are zero, report bias percentage as undefined.

### Equal-weight RMSSE

For each pair, take the mean squared daily forecast error in the window.
Divide by the mean squared change from one listed training day to the next,
then take the square root. Exclude days before the first price. This measures
error relative to the pair's historical variation. A score of 1 means the
two mean squares match. It does not establish a win against a forecast
on the same future dates.

Give each eligible pair one vote in the mean and median. With fewer than
two listed days or constant listed sales, leave RMSSE undefined. Report
the excluded count and retain these pairs in unit-based measures.
Use the same eligible pairs for every model in a window.

### Checks for rare sales

Use [score_pairs and score_report](../src/demand_forecasting/evaluation.py)
once per forecast window. Supply training data and labels at the same cutoff,
then daily actuals and forecasts in matching row order. Use all pairs.

- Compare against an all-zero forecast and the strongest simple baseline.
  The default reference is zero. Report the percentage of pairs with smaller
  total daily absolute error and the percentage tied with the reference.
- Report MAE on positive days and total forecast units on zero days.
  Leave positive-day MAE blank when there are no positive days.
- For each pair, take the absolute difference between total forecast and
  actual units over 28 days. Average these differences across pairs.
  Compare with daily MAE to catch timing errors hidden by correct totals.
- Show separate results for current long gaps with and without previous
  recoveries, cold starts and all-zero evaluation windows. The last group
  is known only after scoring. Groups overlap, so never sum their scores.

## Cold starts and short histories

Assume planners supply the list of pairs to forecast at the cutoff. Use
only listed history. When there are too few days for a rule, average the
available listed days. A priced pair that sold zero units has real history.

For a requested pair with no listed days, try the median daily rate of
the same product across other listed stores. If unavailable, use the
department median across listed pairs, then zero if no peers exist.
Apply the rate across the entire window and compare with predicting zero.
Do not choose a start day from later prices or sales. Without a planning
list, a previously unknown pair needs separate coverage reporting.

## Evaluation rules

- Train on earlier dates and evaluate on later dates.
- Use the same 28-day evaluation windows for every model.
- Compare models with naive, seasonal-naive, and moving-average baselines.
- Never use future actual sales to construct forecast inputs.
- Keep a final 28-day test window untouched during model selection.
- Use the expanding training periods below for the default M5 run.
- Report each backtest window separately.
- Report results overall and by store, category, demand volume,
  and demand intermittency.
- Define demand segments using training data only.
- Do not describe WAPE as "100 minus forecast accuracy."
- Do not claim inventory savings from forecast metrics alone.

## Default evaluation dates

Phase 2 uses Jan 29, 2011 through Jan 31, 2016 for exploration.
The default configuration reserves three backtests and one final test.
Each training period starts on Jan 29, 2011. All dates are inclusive.

| Window | Train through | Forecast dates in 2016 | M5 days |
|---|---|---|---|
| 1 | Jan 31, 2016 | Feb 1 to Feb 28 | d_1830 to d_1857 |
| 2 | Feb 28, 2016 | Feb 29 to Mar 27 | d_1858 to d_1885 |
| 3 | Mar 27, 2016 | Mar 28 to Apr 24 | d_1886 to d_1913 |
| Final test | Apr 24, 2016 | Apr 25 to May 22 | d_1914 to d_1941 |

Recalculate the [volume and frequency groups](phase-2.md) at each cutoff.
The saved Phase 2 training arrays cover the first training period only.
Later windows must extend the training history using only observations
available by the corresponding cutoff.

## Later additions

Consider WRMSSE for comparison with the M5 evaluation approach.
Add interval coverage and interval width when interval forecasts exist.

## Model selection

Compare the arithmetic mean of the three backtest WAPEs, giving each
window equal weight. Use the lowest mean among simple baselines as the
reference. Keep the reference on a tie. Before accepting a lower WAPE,
review mean RMSSE, absolute bias and intermittent and slow-group MAE.
If any worsen, keep the reference pending a documented trade-off decision.
Inspect results for cold starts and previous recoveries in each window.
Use the final test once after selecting the model.
