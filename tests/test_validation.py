import numpy as np
import pandas as pd
import pytest

from demand_forecasting.validation import (
    check_calendar, check_sales, read_table, weekly_prices,
)


def sample_sales():
    return pd.DataFrame({
        "id": ["A_CA_1_evaluation"], "item_id": ["A"], "dept_id": ["D"],
        "cat_id": ["C"], "store_id": ["CA_1"], "state_id": ["CA"],
        "d_1": [2], "d_2": [0],
    })


def test_header_errors(tmp_path):
    source = tmp_path / "sales.csv"
    source.write_text("id,d_1,d_1\nA,1,2\n")
    with pytest.raises(ValueError, match="duplicate headers"):
        read_table(source, ["id"])
    source.write_text("id,d_1\nA,1\n")
    with pytest.raises(ValueError, match="missing"):
        read_table(source, ["id", "d_2"])


@pytest.mark.parametrize("bad_units", [-1, np.nan, 1.5, np.inf])
def test_invalid_units(bad_units):
    sales = sample_sales()
    sales["d_2"] = bad_units
    with pytest.raises(ValueError, match="Invalid sales"):
        check_sales(sales, ["d_1", "d_2"])


def test_sales_day_order_and_duplicates():
    sales = sample_sales()
    check_sales(sales, ["d_1", "d_2"])
    with pytest.raises(ValueError, match="out-of-order"):
        check_sales(sales, ["d_2", "d_1"])
    with pytest.raises(ValueError, match="duplicate"):
        check_sales(pd.concat([sales, sales]), ["d_1", "d_2"])


def test_calendar_allows_blank_events_but_no_missing_dates():
    calendar = pd.DataFrame({
        "date": ["2011-01-29", "2011-01-30"], "d": ["d_1", "d_2"],
        "weekday": ["Saturday", "Sunday"], "wday": [1, 2], "wm_yr_wk": 1,
        "month": 1, "year": 2011, "snap_CA": 0, "snap_TX": 0, "snap_WI": 0,
        "event_name_1": None, "event_type_1": None,
        "event_name_2": None, "event_type_2": None,
    })
    check_calendar(calendar)
    calendar.loc[1, "date"] = "2011-01-31"
    with pytest.raises(ValueError, match="Missing"):
        check_calendar(calendar)


def test_prices_follow_sales_rows_and_calendar_order():
    sales = pd.DataFrame({"store_id": ["CA_1", "CA_1"], "item_id": ["B", "A"]})
    calendar = pd.DataFrame({"wm_yr_wk": [1, 1, 2]})
    prices = pd.DataFrame({
        "store_id": "CA_1", "item_id": ["A", "B"],
        "wm_yr_wk": [2, 1], "sell_price": [1.99, 2.99],
    })
    wide = weekly_prices(sales, calendar, prices)
    assert wide.iloc[0, 0] == 2.99
    assert np.isnan(wide.iloc[0, 1])
    assert wide.iloc[1, 1] == 1.99
    with pytest.raises(ValueError, match="duplicate"):
        weekly_prices(sales, calendar, pd.concat([prices, prices]))
    with pytest.raises(ValueError, match="different"):
        weekly_prices(sales, calendar, prices.iloc[:1])
    with pytest.raises(ValueError, match="week"):
        weekly_prices(sales, calendar, prices.assign(wm_yr_wk=3))
    for price in [0, -1, np.nan, np.inf]:
        with pytest.raises(ValueError, match="price"):
            weekly_prices(sales, calendar, prices.assign(sell_price=price))
