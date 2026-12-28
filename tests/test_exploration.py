import numpy as np
import pandas as pd
import pytest

from demand_forecasting.exploration import (
    calendar_tables, describe_series, inspect_coverage, price_changes, training_history,
)


def test_reserved_sales_and_prices_do_not_enter_training():
    calendar = pd.DataFrame({"wm_yr_wk": [1, 1, 2, 2, 3, 3]})
    units = np.array([[1, 2, 900, 900, 900, 900]])
    weekly = pd.DataFrame({1: [4], 2: [999], 3: [999]})
    dates, history, prices = training_history(calendar, units, weekly, 2, 1)
    assert len(dates) == 2
    assert history.tolist() == [[1, 2]]
    assert prices.columns.tolist() == [1]
    with pytest.raises(ValueError):
        training_history(calendar, units, weekly, 3, 1)


def test_missing_prices_and_launch():
    calendar = pd.DataFrame({"wm_yr_wk": [1, 1, 2, 2, 3, 3]})
    units = np.array([[0, 0, 1, 0, 0, 0]])
    prices = pd.DataFrame({1: [np.nan], 2: [1.25], 3: [np.nan]})
    starts, gaps = inspect_coverage(units, calendar, prices)
    assert starts.tolist() == [2]
    assert gaps.tolist() == [2]
    units[0, -1] = 1
    with pytest.raises(ValueError, match="without a price"):
        inspect_coverage(units, calendar, prices)


def test_zero_runs_and_classification():
    labels = pd.DataFrame({"item_id": ["A", "B", "C", "D"]})
    units = np.array([[0, 0, 8, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 1, 0]])
    series = describe_series(labels, units, np.array([0, 4, 0, 2]), np.zeros(4), 2)
    assert series["longest_zero_run"].tolist() == [2, 0, 4, 1]
    assert series["trailing_zeros"].tolist() == [1, 0, 4, 1]
    assert series["long_zero_flag"].tolist() == [True, False, True, False]
    assert series["volume"].tolist() == ["fast", "unlisted", "slow", "medium"]
    assert series["frequency"].tolist() == ["intermittent", "unlisted", "no sales", "intermittent"]
    assert np.isnan(series.loc[1, "zero_share"])


def test_price_flags_skip_gaps_and_include_boundary():
    pairs = pd.MultiIndex.from_tuples([("CA_1", "A")], names=["store_id", "item_id"])
    prices = pd.DataFrame([[2, 3, np.nan, 10, 5]], index=pairs)
    flags = price_changes(prices, 50)
    assert flags["change_pct"].tolist() == [50, -50]


def test_dual_events_and_state_specific_snap():
    calendar = pd.DataFrame({
        "d": ["d_1", "d_2"], "month": [1, 1], "weekday": ["Saturday", "Sunday"],
        "event_name_1": ["A", None], "event_name_2": ["B", None],
        "snap_CA": [1, 0], "snap_TX": [0, 1],
    })
    series = pd.DataFrame({"state_id": ["CA", "TX"], "pre_listing_days": [0, 1]})
    tables = calendar_tables(calendar, np.array([[1, 2], [0, 4]]), series)
    events = tables["event"].set_index("event")
    assert events["units"].to_dict() == {"A": 1, "B": 1, "No event": 6}
    snap = tables["snap"].set_index(["state_id", "snap"])
    assert snap.loc[("CA", 1), "units"] == 1
    assert snap.loc[("TX", 1), "units"] == 4
    assert tables["daily"]["listed_days"].tolist() == [1, 2]
