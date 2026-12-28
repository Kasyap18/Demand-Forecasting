import numpy as np
import pandas as pd

from demand_forecasting.exploration import price_changes
from demand_forecasting.review import (
    audit_cold_starts, cold_starts, price_coverage, price_sensitivity, recoveries,
)


def test_internal_and_trailing_missing_weeks():
    prices = pd.DataFrame([[np.nan, 1, 2], [2, np.nan, 1], [1, 2, np.nan]])
    counts = price_coverage(prices)
    assert counts["pairs_missing_first_price_week"] == 1
    assert counts["pairs_with_internal_price_gap"] == 1
    assert counts["pairs_with_trailing_price_gap"] == 1


def test_recovery_excludes_leading_and_unfinished_gaps():
    series = pd.DataFrame({
        "store_id": "A", "item_id": ["x", "y", "z"], "trailing_zeros": [2, 3, 0],
    })
    units = np.array([[0, 0, 1, 0, 0, 4, 0, 0],
                      [0, 0, 0, 0, 1, 0, 0, 0],
                      [2, 0, 0, 2, 0, 0, 0, 3]])
    quiet, events = recoveries(series, units, pd.Series(range(8)), 2)
    assert quiet["recoveries"].tolist() == [1, 0]
    assert events["gap_days"].tolist() == [2]
    assert events["returned"].tolist() == [5]
    assert events["selling_days_after"].tolist() == [1]
    empty, events = recoveries(series, units, pd.Series(range(8)), 28)
    assert empty.empty and events.empty


def test_overlapping_changes_count_each_day_once():
    pairs = pd.MultiIndex.from_tuples([("A", "x")], names=["store_id", "item_id"])
    prices = pd.DataFrame([[1, 1, 0.5, 1]], index=pairs, columns=[1, 2, 3, 4])
    series = pairs.to_frame(index=False).assign(
        volume="fast", units_per_day=2.2, listed_days=5, units=11,
    )
    dates = pd.DataFrame({"wm_yr_wk": [1, 1, 2, 3, 4]})
    sales = np.array([[0, 0, 0, 11, 0]])
    changed = price_sensitivity(series, sales, dates, prices, price_changes(prices, 50))
    assert changed.loc[0, "removed_days"] == 3
    assert changed.loc[0, "revised_rate"] == 0
    assert changed.loc[0, "revised_volume"] == "slow"
    assert changed.loc[0, "changed"]
    assert price_sensitivity(series, sales, dates, prices, price_changes(prices, 1000)).empty


def test_no_remaining_days_is_unscored():
    pairs = pd.MultiIndex.from_tuples([("A", "x")], names=["store_id", "item_id"])
    prices = pd.DataFrame([[0.01, 9]], index=pairs, columns=[1, 2])
    series = pairs.to_frame(index=False).assign(
        volume="fast", units_per_day=2, listed_days=2, units=4,
    )
    dates = pd.DataFrame({"wm_yr_wk": [1, 2]})
    result = price_sensitivity(series, np.array([[4, 0]]), dates, prices, price_changes(prices, 1000))
    assert np.isnan(result.loc[0, "revised_rate"])
    assert not result.loc[0, "changed"]


def test_peer_fallback_and_retrospective_audit_exclude_final_test():
    series = pd.DataFrame({
        "store_id": ["A", "B", "C", "C", "C"], "item_id": ["x", "x", "x", "y", "z"],
        "dept_id": ["D", "D", "D", "D", "E"], "listed_days": [2, 2, 0, 0, 0],
        "units_per_day": [1, 3, np.nan, np.nan, np.nan],
    })
    cold = cold_starts(series)
    assert cold["fallback_rate"].tolist() == [2, 2, 0]
    assert cold["source"].tolist() == ["same item", "department", "zero"]
    dates = pd.DataFrame({"wm_yr_wk": range(8), "date": range(8)})
    sales = np.zeros((5, 8))
    sales[2, 4] = 1
    sales[3, 6] = 10
    prices = pd.DataFrame(np.nan, index=range(5), columns=range(8))
    prices.iloc[2, 3:] = 2
    prices.iloc[3, 6:] = 1
    audit = audit_cold_starts(cold, dates, sales, prices, 2, 2)
    assert audit.at[2, "price_backtest"] == 1
    assert audit.at[2, "sale_backtest"] == 2
    assert pd.isna(audit.at[3, "sale_date"]) and pd.isna(audit.at[3, "price_date"])
    assert "sale_date" not in cold
