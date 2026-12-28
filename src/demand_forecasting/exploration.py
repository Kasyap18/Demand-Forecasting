"""Summaries of observed sales. Each row is one product in one store."""

import numpy as np
import pandas as pd


def training_history(calendar, units, weekly, horizon, windows):
    """Keep one final test window in addition to the backtest windows."""
    end = units.shape[1] - horizon * (windows + 1)
    if horizon < 1 or windows < 1 or end < 1:
        raise ValueError("Need positive windows and at least one training day")
    dates = calendar.iloc[:end].copy()
    weeks = dates["wm_yr_wk"].unique()
    return dates, units[:, :end], weekly[weeks]


def inspect_coverage(units, calendar, weekly):
    """Count days without a price before and after the first listing."""
    missing = weekly.isna().to_numpy()
    week_numbers = weekly.columns.get_indexer(calendar["wm_yr_wk"])
    if (week_numbers < 0).any():
        raise ValueError("A sales day has no matching week")
    listed = np.zeros(len(units), dtype=bool)
    before = np.zeros(len(units), dtype=int)
    gaps = np.zeros(len(units), dtype=int)
    for day, week in enumerate(week_numbers):
        no_price = missing[:, week]
        if (no_price & (units[:, day] > 0)).any():
            raise ValueError(f"Positive sales without a price on d_{day + 1}")
        listed = listed | ~no_price
        before += ~listed
        gaps += listed & no_price
    return before, gaps


def price_changes(weekly, threshold):
    """Return one row per large change between consecutive weeks."""
    previous = weekly.shift(1, axis="columns")
    change = 100 * (weekly / previous - 1)
    # Round before comparing so a 50% change counts even with floating point noise.
    rows, cols = np.where(change.abs().round(6) >= threshold)
    result = weekly.index.to_frame(index=False).iloc[rows].copy()
    result["wm_yr_wk"] = weekly.columns[cols]
    result["previous_price"] = previous.to_numpy()[rows, cols]
    result["sell_price"] = weekly.to_numpy()[rows, cols]
    result["change_pct"] = change.to_numpy()[rows, cols].round(2)
    return result


def volume_group(rate):
    """Use the same cutoffs before and after excluding flagged price weeks."""
    group = pd.Series("medium", index=rate.index)
    group[rate < 0.5] = "slow"
    group[rate >= 2] = "fast"
    group[rate.isna()] = "unlisted"
    return group


def describe_series(labels, units, before, gaps, long_zero_days):
    """Count zeros from the first priced day, including days with later gaps."""
    result = labels.copy()
    result["pre_listing_days"] = before
    result["missing_price_days"] = gaps
    result["listed_days"] = units.shape[1] - before
    result["units"] = units.sum(axis=1)
    result["selling_days"] = (units > 0).sum(axis=1)
    result["zero_days"] = result["listed_days"] - result["selling_days"]

    # A run grows by one on a zero day and resets when a unit sells.
    run = np.zeros(len(units), dtype=int)
    longest = np.zeros(len(units), dtype=int)
    for day in range(units.shape[1]):
        zero = (day >= before) & (units[:, day] == 0)
        run = np.where(zero, run + 1, 0)
        longest = np.maximum(longest, run)
    result["longest_zero_run"] = longest
    result["trailing_zeros"] = run
    result["long_zero_flag"] = longest >= long_zero_days

    # Volume and frequency answer different questions. A bulk sale can be rare.
    days = result["listed_days"].replace(0, np.nan)
    rate = result["units"] / days
    result["units_per_day"] = rate
    result["zero_share"] = result["zero_days"] / days
    result["volume"] = volume_group(rate)
    result["frequency"] = "regular"
    result.loc[result["zero_share"] >= 0.5, "frequency"] = "intermittent"
    result.loc[result["selling_days"] == 0, "frequency"] = "no sales"
    result.loc[days.isna(), "frequency"] = "unlisted"
    return result


def summarize(table, group):
    """Compare groups using total units and units per listed item-store-day."""
    totals = table.groupby(group)[["units", "listed_days"]].sum()
    totals["units_per_day"] = totals["units"] / totals["listed_days"].replace(0, np.nan)
    return totals.reset_index()


def calendar_tables(calendar, units, series):
    daily = calendar.copy()
    daily["units"] = units.sum(axis=0)
    # Count launches on each date, then take a running total.
    launches = np.bincount(series["pre_listing_days"], minlength=len(daily) + 1)
    daily["listed_days"] = launches[:-1].cumsum()
    daily["new_listings"] = launches[:-1]
    seasons = ["Winter", "Spring", "Summer", "Autumn"]
    daily["season"] = daily["month"].map(lambda month: seasons[(month % 12) // 3])
    tables = {"daily": daily}
    for group in ["weekday", "season", "month"]:
        tables[group] = summarize(daily, group)

    events = daily.melt(
        id_vars=["d", "units", "listed_days"],
        value_vars=["event_name_1", "event_name_2"], value_name="event",
    ).dropna(subset=["event"])
    ordinary = daily[daily["event_name_1"].isna() & daily["event_name_2"].isna()]
    events = pd.concat([events, ordinary.assign(event="No event")])
    tables["event"] = summarize(events, "event")
    tables["event"]["days"] = events.groupby("event")["d"].nunique().values

    # Each state has its own SNAP calendar. Match it to sales in that state only.
    state_tables = []
    for state, rows in series.groupby("state_id").indices.items():
        starts = series.iloc[rows]["pre_listing_days"]
        counts = np.bincount(starts, minlength=len(daily) + 1)
        state_tables.append(pd.DataFrame({
            "state_id": state,
            "snap": daily[f"snap_{state}"],
            "units": units[rows].sum(axis=0),
            "listed_days": counts[:-1].cumsum(),
        }))
    tables["snap"] = summarize(pd.concat(state_tables), ["state_id", "snap"])
    return tables
