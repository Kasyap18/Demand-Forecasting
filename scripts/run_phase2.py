"""Run from the project root with python scripts/run_phase2.py."""

import hashlib
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from demand_forecasting.charts import save_charts
from demand_forecasting.config import load_config
from demand_forecasting.exploration import (
    calendar_tables, describe_series, inspect_coverage, price_changes,
    summarize, training_history,
)
from demand_forecasting.logging_config import setup_logging
from demand_forecasting.review import (
    audit_cold_starts, cold_starts, price_coverage, price_sensitivity, recoveries,
)
from demand_forecasting.tracking import save_experiment
from demand_forecasting.validation import load_m5


def save_dataset(folder, series, calendar, units, weekly):
    """Keep daily sales and weekly prices compact, linked by row and week."""
    folder.mkdir(parents=True, exist_ok=True)
    dates = calendar.copy()
    dates["week_index"] = weekly.columns.get_indexer(dates["wm_yr_wk"])
    dates.to_csv(folder / "calendar.csv", index=False)
    series.to_csv(folder / "series.csv", index=False)
    np.save(folder / "sales.npy", units)
    np.save(folder / "weekly_prices.npy", weekly.to_numpy())


def main():
    config = load_config()
    setup_logging(config["logging"]["level"])
    settings = config["exploration"]
    raw = ROOT / config["data"]["raw_dir"]
    processed = ROOT / config["data"]["processed_dir"] / "phase2"
    output = ROOT / "reports" / "tables" / "phase2"
    output.mkdir(parents=True, exist_ok=True)

    logging.info("Checking all three source files in %s", raw)
    labels, calendar, sales, weekly = load_m5(raw)
    before, gaps = inspect_coverage(sales, calendar.iloc[:sales.shape[1]], weekly)
    logging.info("Validated %s series and %s sales days", *sales.shape)

    dates, units, prices = training_history(
        calendar, sales, weekly, config["forecast"]["horizon_days"], settings["backtest_windows"]
    )
    logging.info("Exploring %s to %s", dates["date"].iloc[0], dates["date"].iloc[-1])
    starts, missing = inspect_coverage(units, dates, prices)
    series = describe_series(labels, units, starts, missing, settings["long_zero_days"])
    changes = price_changes(prices, settings["price_change_percent"])
    tables = calendar_tables(dates, units, series)
    tables["price_changes"] = changes
    quiet, episodes = recoveries(series, units, dates["date"], settings["long_zero_days"])
    tables["quiet_pairs"] = quiet
    tables["recoveries"] = episodes
    series["recovery_group"] = "outside long gap"
    series.loc[quiet.index, "recovery_group"] = "no prior recovery"
    series.loc[quiet.index[quiet["recoveries"] > 0], "recovery_group"] = "prior recovery"

    sensitivity = price_sensitivity(series, units, dates, prices, changes)
    tables["price_sensitivity"] = sensitivity
    tables["volume_changes"] = sensitivity[sensitivity["changed"]]
    extreme = price_changes(prices, 1000)
    tables["extreme_sensitivity"] = price_sensitivity(series, units, dates, prices, extreme)

    cold = cold_starts(series)
    tables["cold_starts"] = cold
    # Retrospective dates only go to a separate report. Never add them to series.csv.
    tables["cold_start_audit"] = audit_cold_starts(
        cold, calendar, sales, weekly, len(dates), config["forecast"]["horizon_days"]
    )
    for group in ["store_id", "cat_id", "dept_id", "item_id", "volume", "frequency"]:
        tables[group] = summarize(series, group)
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False)

    save_dataset(processed, series, dates, units, prices)
    save_charts(tables, prices, ROOT / "reports" / "figures" / "phase2")
    counts = {
        **price_coverage(weekly),
        "training_trailing_long_zeros": len(quiet),
        "training_pairs_with_recovery": int((quiet["recoveries"] > 0).sum()),
        "training_pairs_with_multiple_recoveries": int((quiet["recoveries"] >= 2).sum()),
        "training_pairs_with_60_day_recovery": int((quiet["max_gap_days"] >= 60).sum()),
        "training_price_affected_pairs": len(sensitivity),
        "training_volume_changes": len(tables["volume_changes"]),
        "training_extreme_increases": len(extreme),
        "training_extreme_volume_changes": int(tables["extreme_sensitivity"]["changed"].sum()),
        "training_unlisted_pairs": len(cold),
        "all_calendar_days": len(calendar),
        "all_sales_days": sales.shape[1],
        "all_price_rows": int(weekly.count().sum()),
        "all_pre_listing_days": int(before.sum()),
        "all_later_price_gaps": int(gaps.sum()),
        "series": len(series),
        "training_days": len(dates),
        "training_pre_listing_days": int(starts.sum()),
        "training_later_price_gaps": int(missing.sum()),
        "training_units": int(units.sum()),
        "training_listed_days": int(series["listed_days"].sum()),
        "training_zero_days": int(series["zero_days"].sum()),
        "training_series_with_long_zeros": int(series["long_zero_flag"].sum()),
        "training_price_flags": len(changes),
    }
    pd.Series(counts, name="count").to_csv(output / "validation.csv", index_label="check")
    config["tracking"]["experiment_name"] = "phase2-data-validation"
    config["training_end"] = dates["date"].iloc[-1]
    config["source_sha256"] = {}
    for filename in ["calendar.csv", "sales_train_evaluation.csv", "sell_prices.csv"]:
        with (raw / filename).open("rb") as source:
            config["source_sha256"][filename] = hashlib.file_digest(source, "sha256").hexdigest()
    record = save_experiment(config, counts, ROOT, notes="Training EDA and separate cold-start audit")
    logging.info("Saved data to %s, tables to %s and record to %s", processed, output, record)


if __name__ == "__main__":
    main()
