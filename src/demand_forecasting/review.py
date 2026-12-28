"""Extra Phase 2 checks. Keep retrospective audits separate from training data."""

import numpy as np
import pandas as pd

from .exploration import volume_group


def price_coverage(weekly):
    """Count missing weeks between prices separately from missing weeks at the end."""
    present = weekly.notna().to_numpy()
    seen = np.maximum.accumulate(present, axis=1)
    # A week with a later price belongs to an internal gap if it is missing.
    later = np.maximum.accumulate(present[:, ::-1], axis=1)[:, ::-1]
    internal = seen & ~present & later
    return {
        "all_calendar_weeks": weekly.shape[1],
        "pairs_missing_first_price_week": int((~present[:, 0]).sum()),
        "pairs_with_internal_price_gap": int(internal.any(axis=1).sum()),
        "pairs_with_trailing_price_gap": int((seen[:, -1] & ~present[:, -1]).sum()),
    }


def recoveries(series, units, dates, minimum):
    """Look for completed gaps among pairs currently in a long quiet period."""
    cohort = series.loc[series["trailing_zeros"] >= minimum,
                        ["store_id", "item_id", "trailing_zeros"]].copy()
    episodes = []
    for row in cohort.index:
        sales = units[row]
        sold = np.flatnonzero(sales > 0)
        # Two consecutive selling dates surround one completed gap.
        for left, right in zip(sold[:-1], sold[1:]):
            gap = right - left - 1
            if gap < minimum:
                continue
            before = sales[max(0, left - 27):left + 1]
            after = sales[right:right + 28]
            episodes.append({
                "row": row, "store_id": series.at[row, "store_id"],
                "item_id": series.at[row, "item_id"],
                "gap_start": dates.iloc[left + 1], "gap_end": dates.iloc[right - 1],
                "gap_days": gap, "returned": dates.iloc[right],
                "units_before": before.sum(), "units_after": after.sum(),
                "selling_days_after": np.count_nonzero(after),
            })

    details = pd.DataFrame(episodes, columns=[
        "row", "store_id", "item_id", "gap_start", "gap_end", "gap_days",
        "returned", "units_before", "units_after", "selling_days_after",
    ])
    by_pair = details.groupby("row")
    cohort["recoveries"] = by_pair.size().reindex(cohort.index, fill_value=0)
    for field in ["gap_days", "selling_days_after"]:
        maximum = by_pair[field].max()
        cohort["max_" + field] = maximum.reindex(cohort.index, fill_value=0).astype(int)
    return cohort, details.drop(columns="row")


def price_sensitivity(series, units, dates, weekly, changes):
    """Recompute volume after excluding both sides of each price change."""
    result = series[["store_id", "item_id", "volume", "units_per_day"]].copy()
    # Mark each week once, even if it belongs to two consecutive price changes.
    skip = np.zeros(weekly.shape, dtype=bool)
    pairs = pd.MultiIndex.from_frame(changes[["store_id", "item_id"]])
    rows = weekly.index.get_indexer(pairs)
    cols = weekly.columns.get_indexer(changes["wm_yr_wk"])
    if (rows < 0).any() or (cols < 1).any():
        raise ValueError("Price change has no matching pair or previous week")
    skip[rows, cols] = True
    skip[rows, cols - 1] = True

    removed_units = np.zeros(len(series), dtype=np.int64)
    removed_days = np.zeros(len(series), dtype=int)
    # The last training week may contain fewer than seven days.
    for week, days in dates.groupby("wm_yr_wk").indices.items():
        excluded = np.flatnonzero(skip[:, weekly.columns.get_loc(week)])
        removed_units[excluded] += units[np.ix_(excluded, days)].sum(axis=1)
        removed_days[excluded] += len(days)

    result["removed_days"] = removed_days
    result["removed_units"] = removed_units
    remaining = series["listed_days"] - removed_days
    rate = (series["units"] - removed_units) / remaining.replace(0, np.nan)
    result["revised_rate"] = rate
    result["revised_volume"] = volume_group(rate)
    result.loc[remaining == 0, "revised_volume"] = "no remaining days"
    result["changed"] = (remaining > 0) & (result["volume"] != result["revised_volume"])
    return result[removed_days > 0]


def cold_starts(series):
    """Identify pairs without local history using only the training cutoff."""
    listed = series[series["listed_days"] > 0]
    peers = listed.groupby("item_id")["store_id"].nunique()
    cold = series.loc[series["listed_days"] == 0, ["store_id", "item_id"]].copy()
    cold["other_stores"] = cold["item_id"].map(peers).fillna(0).astype(int)
    # Assume the pair is on the planning list. The actual launch date is unknown.
    item_rates = listed.groupby("item_id")["units_per_day"].median()
    department_rates = listed.groupby("dept_id")["units_per_day"].median()
    cold["fallback_rate"] = cold["item_id"].map(item_rates)
    cold["source"] = "same item"
    cold.loc[cold["fallback_rate"].isna(), "source"] = "department"
    departments = series.loc[cold.index, "dept_id"]
    cold["fallback_rate"] = cold["fallback_rate"].fillna(departments.map(department_rates))
    cold.loc[cold["fallback_rate"].isna(), "source"] = "zero"
    cold["fallback_rate"] = cold["fallback_rate"].fillna(0.0)
    return cold


def audit_cold_starts(cold, calendar, sales, weekly, cutoff, horizon):
    """Check first appearances retrospectively. Exclude the final test window."""
    stop = sales.shape[1] - horizon
    future = calendar.iloc[cutoff:stop]
    audit = cold[["store_id", "item_id"]].copy()
    for name in ["price", "sale"]:
        audit[name + "_date"] = pd.NA
        audit[name + "_backtest"] = pd.NA
    for row in cold.index:
        priced = weekly.iloc[row].reindex(future["wm_yr_wk"]).notna().to_numpy()
        sold = sales[row, cutoff:stop] > 0
        for name, observed in [("price", priced), ("sale", sold)]:
            found = np.flatnonzero(observed)
            if len(found):
                day = found[0]
                audit.at[row, name + "_date"] = future.iloc[day]["date"]
                audit.at[row, name + "_backtest"] = 1 + day // horizon
    return audit
