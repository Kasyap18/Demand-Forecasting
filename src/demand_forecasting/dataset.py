"""Read a single time series from the processed training files."""

import numpy as np
import pandas as pd


def item_history(folder, store, item):
    labels = pd.read_csv(folder / "series.csv")
    match = (labels["store_id"] == store) & (labels["item_id"] == item)
    if match.sum() != 1:
        raise ValueError(f"Expected one series for {store} and {item}")
    row = labels.index[match][0]
    state = labels.loc[row, "state_id"]
    days = pd.read_csv(folder / "calendar.csv", parse_dates=["date"])
    prices = np.load(folder / "weekly_prices.npy", mmap_mode="r")
    sales = np.load(folder / "sales.npy", mmap_mode="r")

    # The arrays follow series.csv row order. Prices use one column per week.
    days["sell_price"] = prices[row, days["week_index"]]
    days["units"] = sales[row]
    days["snap"] = days[f"snap_{state}"]
    start = labels.loc[row, "pre_listing_days"]
    return days.iloc[start:].reset_index(drop=True)
