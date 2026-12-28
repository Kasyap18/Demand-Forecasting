# Phase 2 results and walkthrough

The M5 evaluation files passed the structural checks. We can start baseline comparisons using the history through January 31, 2016. The main risks are sparse sales, uncertain product availability and extreme price changes.

## Run the analysis

From the repository root, with the three files in [the setup guide](setup.md) in place, run these commands in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/run_phase2.py
.\.venv\Scripts\python.exe -m pytest -q
```

Open [the walkthrough notebook](../notebooks/eda/phase2.ipynb) in a notebook editor with the project's .venv selected. Run the cells in order. Change the item or store in the second code cell to explore another series.

The figures and counts below describe the supplied M5 release with the default settings. Rerunning the script refreshes the local tables, figures and processed data. It also saves a new JSON record with input file hashes, settings and counts. This written summary stays fixed.

## 1. Validate the source files

[validation.py](../src/demand_forecasting/validation.py) checks the input tables. Each item and store combination identifies one sales row. Each day column identifies one calendar date. A price needs three keys because a store can change an item's price every week.

| Source | Coverage | Check result |
|---|---|---|
| Sales | 30,490 pairs × 1,941 days | Unique series and pairs, ordered days, complete nonnegative integer units |
| Calendar | 1,969 days from Jan 29, 2011 to Jun 19, 2016 | Consecutive dates, consistent week blocks, valid SNAP flags and paired event fields |
| Prices | 6,841,121 item-store-week rows | Unique keys, positive finite prices, matching pairs and weeks |
| Sales joined to prices | 59,181,090 item-store-days | 12,299,413 days before first price, zero later gaps and zero positive sales without prices |

Calendar event fields can be blank. Sales end on May 22, 2016. The extra 28 calendar days have no observed sales in this release. We never fill them with zeros.

[exploration.py](../src/demand_forecasting/exploration.py) checks price coverage day by day across all stores. Training summaries use the first 1,829 days. The [evaluation plan](evaluation-plan.md) lists the reserved dates. In addition to full-file integrity checks, a separate audit uses backtest records to investigate the eight pairs without local price history. It excludes the final test.

Across 282 calendar weeks, 19,558 pairs initially lacked a price. Once prices appeared, no pair had an internal gap or stopped reporting prices before the last week. This supports the first-price rule but cannot rule out earlier recording failures or a product disappearing from shelves while its price stayed on file.

## 2. Decide when to count a product

Use the first day of the first priced week as an estimated listing date. Weekly prices cannot identify the exact launch day. The 10,932 pairs with prices on day one may have been available earlier. Eight pairs have no price in the training period and require a cold-start rule in Phase 3. Two more have a price but no recorded sale by the cutoff.

Exclude the 12,299,317 training days before first price from rate calculations. Keep all later zero sales. A gap in price after listing stays missing and gets counted separately. A positive sale without a price stops this pipeline for review.

For example, an item that sold 12 units over 6 listed days averaged 2 units per listed day. Counting 6 earlier days before listing would incorrectly halve that estimate.

## 3. Compare sales patterns

Training sales total **62,160,048 units** across 43,466,893 listed item-store-days. The rates below divide group units by the number of listed item-store-days. This lets us compare groups with different assortment sizes and lengths of history.

![Daily totals and weekday sales rates](../reports/figures/phase2/sales.png)

| View | Observation |
|---|---|
| Store | CA_3 led with 10,650,692 units and 2.41 per listed day. CA_4 averaged 0.90. |
| Category and item | FOODS contributed 42,727,434 units. FOODS_3_090 led all products with 956,199 units across stores. |
| Weekday | Saturday averaged 1.73 units per listed day and Sunday 1.71, compared with 1.25 on Wednesday. Test a weekly seasonal baseline. |
| Season | Summer averaged 1.48 versus 1.40 in winter. Changes in assortment and year can affect the comparison. |
| Event | Across five Christmas dates, sales totaled only 78 units. Investigate store schedules before interpreting this as a demand drop. |
| SNAP | Rates on flagged versus other days were 1.67 vs 1.54 in CA, 1.45 vs 1.30 in TX and 1.50 vs 1.22 in WI. |

We count a date under both events when two coincide. Each named event has few observations. SNAP compares the flag for the store's own state. The comparisons describe associations and cannot isolate the effect of a holiday, benefit program or promotion.

## 4. Review quiet periods and price changes

Zero sales account for 26,011,453 listed days (59.84%). At least one run of 28 or more zeros occurred in 24,120 pairs. For 3,182 pairs such a run was still ongoing at the cutoff. These are review flags. Inventory, store opening, retirement and availability records would be needed to distinguish causes. We keep the observed sales without inventing lost units.

| Group | Working definition using listed training days | Pairs |
|---|---|---:|
| Slow | Fewer than 0.5 units per day | 13,337 |
| Medium | At least 0.5 and below 2 | 12,362 |
| Fast | At least 2 | 4,783 |
| Unlisted | No observed price yet | 8 |

Frequency is a separate grouping. Of the listed pairs, 20,700 sold at least once and had zeros on at least half of days, 9,780 sold on more than half of days, and 2 never sold. Of the fast pairs, 162 also meet the intermittent rule. Very short histories can change groups quickly.

![Example price history and counts of large price changes](../reports/figures/phase2/prices.png)

We flagged 6,596 consecutive weekly changes of at least 50% in either direction. Of these, 2,154 were decreases. The largest increase for WI_1 / HOBBIES_1_338 followed a one-cent price and reached $8.98. Keep the source values and review before using price changes as model inputs. Neither promotion status nor data entry error can be inferred from this alone.

## 5. Check earlier recoveries and price sensitivity

[The review code](../src/demand_forecasting/review.py) counts a recovery only when two sales surround at least 28 consecutive zero days. Of the 3,182 pairs ending in a long gap, 2,854 had recovered before (89.7%), 2,477 had recovered at least twice and 2,515 had recovered after at least 60 days. These groups overlap. The 89.7% describes past experience. It cannot predict the chance of a future return.

The return day starts a 28-day count. At least once, 2,148 pairs sold on seven or more of those days and 1,210 sold on at least fourteen. For example, WI_2 sold 116 units of FOODS_3_236 in the 28 days before a 60-day gap. Sales resumed on June 30, 2014, with 135 units over the following 28 days including that date.

![Earlier sales recoveries and volume group changes](../reports/figures/phase2/review.png)

For each flagged price change, exclude both affected weeks from units and listed days. Count overlapping weeks once and use only observed training days. The original labels stay unchanged. Of 2,610 affected pairs, 15 switched groups in this comparison. Ten went from medium to slow, four from slow to medium and one from fast to medium. A separate check of the 45 increases of at least 1,000% found no switches. This cannot estimate sales at a hypothetical normal price.

## 6. Prepare for forecasts

See the [data dictionary](data-dictionary.md) for the processed layout. For each new forecast date, recompute listing status and segments from available history. Never use later prices, full-period summaries or test sales to construct a historical prediction. Treat unknown future prices as unavailable unless a dated price plan exists.

Each of the eight unlisted pairs had eight or nine other stores with prices for that product. The proposed fallback takes the median of their training sales rates. Retrospectively, all eight first had a recorded price on February 13, 2016 and first sold between February 13 and 17 in Backtest 1. No launch schedule was available on January 31. Keep these dates out of forecast inputs.

Fast pairs account for 63.8% of units. Compare overall WAPE with equal-weight RMSSE, MAE, bias and segment results. See the [evaluation plan](evaluation-plan.md) for short histories, comparisons against zero and rules for undefined scores. Phase 3 will compare the forecasts. No inventory savings have been measured.
