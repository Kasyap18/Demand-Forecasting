import numpy as np
import pandas as pd
import pytest

from demand_forecasting.evaluation import score_pairs, score_report, summarize_scores


def example():
    return pd.DataFrame({
        "store_id": "A", "cat_id": "C", "pre_listing_days": [1, 3],
        "listed_days": [2, 0], "trailing_zeros": [0, 0],
        "volume": ["fast", "unlisted"], "frequency": ["regular", "unlisted"],
        "recovery_group": "outside long gap",
    })


def test_daily_timing_errors_and_group_metrics():
    pairs = score_pairs([[0, 2, 4], [0, 0, 0]], example(), [[0, 4], [0, 0]], [[2, 2], [0, 1]])
    total = summarize_scores(pairs)
    assert total["wape_pct"] == 125
    assert total["bias_pct"] == 25
    assert total["mae"] == 1.25
    assert total["mean_absolute_window_error"] == 0.5
    assert total["positive_day_mae"] == 2
    assert total["zero_day_forecast"] == 3
    assert total["mean_rmsse"] == total["median_rmsse"] == 1
    assert total["undefined_rmsse"] == 1
    assert total["win_pct"] == 0 and total["tie_pct"] == 50
    report = score_report(pairs)
    cold = report[(report.group == "cold_start") & (report.value == True)].iloc[0]
    assert np.isnan(cold.wape_pct) and np.isnan(cold.bias_pct)
    assert np.isnan(cold.positive_day_mae) and np.isnan(cold.mean_rmsse)
    assert cold.mae == 0.5 and cold.forecast_units == 1


def test_constant_history_and_comparison_to_reference():
    pairs = score_pairs([[0, 2, 2], [0, 0, 0]], example(), [[1], [0]], [[1], [0]], [[3], [2]])
    assert pairs["rmsse"].isna().all()
    assert summarize_scores(pairs)["win_pct"] == 100


@pytest.mark.parametrize("bad", [[[1]], [[-1], [0]], [[0], [np.nan]]])
def test_invalid_forecasts(bad):
    with pytest.raises(ValueError):
        score_pairs([[0, 1, 2], [0, 0, 0]], example(), [[1], [0]], bad)


def test_stale_training_cutoff():
    with pytest.raises(ValueError, match="cutoff"):
        score_pairs(np.zeros((2, 4)), example(), [[0], [0]], [[0], [0]])
