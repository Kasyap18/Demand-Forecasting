# M5 data dictionary

## Source tables in data/raw

| File | One row represents | Unique key |
|---|---|---|
| sales_train_evaluation.csv | Daily sales history of one product at one store | id, or the pair of store_id and item_id |
| calendar.csv | One calendar date | d, or date |
| sell_prices.csv | One recorded price for a product in a store during a week | store_id, item_id, wm_yr_wk |

| Column | Meaning |
|---|---|
| id | Series identifier made from item, store and the evaluation suffix |
| item_id, dept_id, cat_id | Product, department and category codes |
| store_id, state_id | Store and state codes |
| d_1 through d_1941 | Units sold on each day, including recorded zeros |
| d, date | Day label and matching calendar date in YYYY-MM-DD format |
| wm_yr_wk | M5 week key shared by calendar and prices. Use calendar order across year boundaries. |
| weekday, wday | English day name and number from Saturday (1) through Friday (7) |
| month, year | Calendar month number and year |
| event_name_1, event_type_1 | First event and its category, both blank when absent |
| event_name_2, event_type_2 | Optional second event and category |
| snap_CA, snap_TX, snap_WI | State-specific Supplemental Nutrition Assistance Program day flags, 1 for flagged and 0 otherwise |
| sell_price | Weekly selling price in dollars. Missing item-store-week rows have unknown price. |

## Training data in data/processed/phase2

The pipeline stores sales and weekly prices separately to avoid repeating every weekly price on seven rows. NumPy's .npy format stores a rectangular array of numbers. The files share row positions, so regenerate them together and preserve their order.

| File | Layout |
|---|---|
| series.csv | One row per item-store pair with original labels and training summaries |
| calendar.csv | One row per training day with the original calendar fields and a zero-based week_index |
| sales.npy | Integer units by series row and calendar row. Keeps raw leading zeros for alignment. |
| weekly_prices.npy | Price by series row and week_index. NaN means no recorded price. |

For example, row 0 of both arrays belongs to row 0 of series.csv. To get the price on day 10, look up week_index on calendar row 9. The [item_history helper](../src/demand_forecasting/dataset.py) performs this lookup, selects the state's SNAP flag, and skips days before listing.

| Series summary | Meaning |
|---|---|
| pre_listing_days | Number of leading days before first recorded price, or entire history when unlisted |
| listed_days | Days from first recorded price through the cutoff, inclusive |
| missing_price_days | Days without a recorded price after listing |
| units, selling_days, zero_days | Total units, number of days with a sale and listed days without a sale |
| units_per_day, zero_share | Units and zero days divided by listed days respectively. Blank for unlisted pairs. |
| longest_zero_run, trailing_zeros | Longest consecutive zero period and length of the current one, in listed days |
| long_zero_flag | True if the longest run reaches the configured threshold |
| volume, frequency | Independent groups defined in the [Phase 2 report](phase-2.md) |
| recovery_group | Outside the current long-gap group, or in it with or without an earlier completed recovery |

## Local output in reports

- `tables/phase2/validation.csv` records counts for the run. Each row names the check and its count.
- `tables/phase2/daily.csv` adds total units, listed pair count (listed_days), first observed listings (new_listings) and season to each calendar date. Winter starts in December, spring in March, summer in June and autumn in September.
- The group tables use the grouping field in the filename. Each reports total units, total listed item-store-days and their ratio. The event table includes the number of distinct dates. SNAP groups by state and flag.
- `tables/phase2/price_changes.csv` lists the affected pairs, current week, previous_price, sell_price and change_pct. The percentage is 100 times the price difference divided by the previous week's price. A missing week breaks the comparison.
- `quiet_pairs.csv` covers pairs ending with a long zero run. The recovery count, longest completed gap and most selling days after any return are separate measures. Zero means no earlier return.
- `recoveries.csv` lists each completed gap for these pairs. Units before and after use up to 28 days immediately before the gap and 28 days starting on the first sale back, limited to available history.
- `price_sensitivity.csv` compares the original and revised rates and groups after excluding both weeks around large changes. Pairs with no days left have a blank revised rate and no comparison. `volume_changes.csv` keeps only switches. `extreme_sensitivity.csv` repeats the comparison for increases of at least 1,000%.
- `cold_starts.csv` uses training history to count other stores listing the item and calculate a candidate daily rate and its source. `cold_start_audit.csv` uses later dates exclusively for retrospective review. Blank dates mean no appearance in the backtest windows.
- `figures/phase2/` contains sales and price charts. `experiments/` contains one JSON record per run with source hashes, settings and validation counts.

The notebook and report use the first training cutoff. Recompute summaries at each new forecast origin to avoid using later information.
