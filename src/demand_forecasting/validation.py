"""Checks for the M5 evaluation release. Stop early if a join would be unsafe."""

import csv

import numpy as np
import pandas as pd


PAIR = ["store_id", "item_id"]
LABELS = ["id", "item_id", "dept_id", "cat_id", "store_id", "state_id"]
EVENTS = ["event_name_1", "event_type_1", "event_name_2", "event_type_2"]
STATES = ["CA", "TX", "WI"]


def check_keys(table, name, columns):
    if table.empty:
        raise ValueError(f"{name} is empty")
    if table[columns].isna().any().any():
        raise ValueError(f"{name} has missing keys in {columns}")
    if table.duplicated(columns).any():
        raise ValueError(f"{name} has duplicate keys in {columns}")


def read_table(path, required):
    # Check first because pandas automatically renames duplicate headers.
    with path.open(encoding="utf-8-sig", newline="") as file:
        header = next(csv.reader(file), [])
    if len(set(header)) != len(header):
        raise ValueError(f"{path.name} has duplicate headers")
    missing = set(required) - set(header)
    if missing:
        raise ValueError(f"{path.name} is missing {sorted(missing)}")
    return pd.read_csv(path)


def check_calendar(calendar):
    check_keys(calendar, "calendar", ["d"])
    check_keys(calendar, "calendar", ["date"])
    dates = pd.to_datetime(calendar["date"], format="%Y-%m-%d")
    expected = pd.date_range("2011-01-29", periods=len(calendar))
    if not (dates == expected).all():
        raise ValueError("Missing or out-of-order calendar dates")
    days = [f"d_{i + 1}" for i in range(len(calendar))]
    if calendar["d"].tolist() != days:
        raise ValueError("Day labels do not match calendar order")
    if calendar.drop(columns=EVENTS).isna().any().any():
        raise ValueError("Missing required calendar values")
    for slot in [1, 2]:
        names = calendar[f"event_name_{slot}"]
        types = calendar[f"event_type_{slot}"]
        if (names.isna() != types.isna()).any():
            raise ValueError("Incomplete event name and type pair")
    for state in STATES:
        if not calendar[f"snap_{state}"].isin([0, 1]).all():
            raise ValueError(f"Invalid SNAP flag for {state}")
    if (calendar["weekday"] != dates.dt.day_name()).any():
        raise ValueError("Incorrect weekday")
    if (calendar["month"] != dates.dt.month).any() or (calendar["year"] != dates.dt.year).any():
        raise ValueError("Incorrect month or year")
    if (calendar["wday"] != np.arange(len(calendar)) % 7 + 1).any():
        raise ValueError("Incorrect M5 weekday number")
    # M5 weeks start on Saturday. Each block of seven days needs a unique week.
    weeks = calendar["wm_yr_wk"]
    starts = weeks.iloc[::7]
    expected_weeks = np.repeat(starts.values, 7)[:len(weeks)]
    if not starts.is_unique or (weeks != expected_weeks).any():
        raise ValueError("Inconsistent week identifiers")


def check_sales(sales, days):
    if [col for col in sales if col.startswith("d_")] != days:
        raise ValueError("Missing, extra or out-of-order sales days")
    check_keys(sales, "sales", PAIR)
    check_keys(sales, "sales", ["id"])
    if sales[LABELS].isna().any().any():
        raise ValueError("Missing product or store labels")
    for child, parent in [("item_id", "dept_id"), ("dept_id", "cat_id"), ("store_id", "state_id")]:
        if sales.groupby(child)[parent].nunique().max() > 1:
            raise ValueError(f"Inconsistent {child} to {parent} mapping")
    if not sales["state_id"].isin(STATES).all():
        raise ValueError("Unknown state")
    if (sales["store_id"].str[:2] != sales["state_id"]).any():
        raise ValueError("Store does not match state")
    if (sales["id"] != sales["item_id"] + "_" + sales["store_id"] + "_evaluation").any():
        raise ValueError("Incorrect series identifier")
    # Work in small batches so checking 59 million values uses less memory.
    for start in range(0, len(days), 100):
        batch = days[start:start + 100]
        units = sales[batch].to_numpy(dtype=float)
        if not np.isfinite(units).all() or (units < 0).any() or (units % 1 != 0).any():
            raise ValueError(f"Invalid sales in {batch[0]} through {batch[-1]}")
        if units.max() > np.iinfo(np.int32).max:
            raise ValueError("Sales exceed the storage limit")


def weekly_prices(sales, calendar, prices):
    """Make row i refer to the same item and store in both tables."""
    check_keys(prices, "prices", PAIR + ["wm_yr_wk"])
    values = prices["sell_price"]
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError("Missing, zero, negative or non-finite price")
    weeks = calendar["wm_yr_wk"].unique()
    if not prices["wm_yr_wk"].isin(weeks).all():
        raise ValueError("Price week missing from calendar")
    wide = prices.pivot(index=PAIR, columns="wm_yr_wk", values="sell_price")
    pairs = pd.MultiIndex.from_frame(sales[PAIR])
    if len(wide) != len(pairs) or not wide.index.isin(pairs).all():
        raise ValueError("Sales and prices have different item-store pairs")
    return wide.reindex(index=pairs, columns=weeks)


def load_m5(raw):
    calendar = read_table(raw / "calendar.csv", [
        "date", "d", "wm_yr_wk", "weekday", "wday", "month", "year",
        *EVENTS, "snap_CA", "snap_TX", "snap_WI",
    ])
    check_calendar(calendar)
    days = [f"d_{n}" for n in range(1, 1942)]
    sales = read_table(raw / "sales_train_evaluation.csv", LABELS + days)
    check_sales(sales, days)
    prices = read_table(raw / "sell_prices.csv", PAIR + ["wm_yr_wk", "sell_price"])
    if len(calendar) != 1969 or len(sales) != 30490 or len(prices) != 6841121:
        raise ValueError("Unexpected row counts for the M5 evaluation release")
    weekly = weekly_prices(sales, calendar, prices)
    return sales[LABELS].copy(), calendar, sales[days].to_numpy(dtype=np.int32), weekly
