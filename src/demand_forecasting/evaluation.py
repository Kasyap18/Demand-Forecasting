"""Score one forecast window. All matrices use one row per pair and one column per day."""

import numpy as np
import pandas as pd


def rmsse_scale(history, starts):
    """Average squared daily change after each pair's estimated listing."""
    scale = np.full(len(history), np.nan)
    for row, start in enumerate(starts):
        listed = history[row, start:]
        if len(listed) >= 2:
            differences = np.diff(listed.astype(float))
            average = np.mean(differences ** 2)
            if average > 0:
                scale[row] = average
    return scale


def score_pairs(history, series, actual, forecast, baseline=None):
    """Keep one record per pair so the same errors can be grouped in different ways."""
    actual = np.asarray(actual, dtype=float)
    forecast = np.asarray(forecast, dtype=float)
    history = np.asarray(history)
    if actual.ndim != 2 or actual.shape != forecast.shape or not actual.size:
        raise ValueError("Actuals and forecasts need matching nonempty pair-by-day shapes")
    if history.ndim != 2 or len(history) != len(series) or len(series) != len(actual):
        raise ValueError("Use the same pairs for history, labels and forecasts")
    if baseline is None:
        baseline = np.zeros_like(actual)
    baseline = np.asarray(baseline, dtype=float)
    if baseline.shape != actual.shape:
        raise ValueError("Baseline shape must match actuals")
    for values in [actual, forecast, baseline, history]:
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Expected finite nonnegative units")
    starts = series["pre_listing_days"].to_numpy()
    if not np.issubdtype(starts.dtype, np.integer) or (starts < 0).any() or (starts > history.shape[1]).any():
        raise ValueError("Invalid listing offsets")
    if not np.array_equal(series["listed_days"], history.shape[1] - starts):
        raise ValueError("Rebuild the series table at this training cutoff")

    error = forecast - actual
    positive = actual > 0
    scale = rmsse_scale(history, starts)
    pairs = series.copy()
    pairs["days"] = actual.shape[1]
    pairs["actual_units"] = actual.sum(axis=1)
    pairs["forecast_units"] = forecast.sum(axis=1)
    pairs["absolute_error"] = np.abs(error).sum(axis=1)
    pairs["total_error"] = np.abs(error.sum(axis=1))
    pairs["positive_days"] = positive.sum(axis=1)
    pairs["positive_error"] = (np.abs(error) * positive).sum(axis=1)
    pairs["zero_day_forecast"] = (forecast * ~positive).sum(axis=1)
    pairs["rmsse"] = np.sqrt(np.mean(error ** 2, axis=1) / scale)
    reference_error = np.abs(baseline - actual).sum(axis=1)
    pairs["beats_baseline"] = pairs["absolute_error"] < reference_error
    pairs["ties_baseline"] = pairs["absolute_error"] == reference_error
    return pairs


def summarize_scores(pairs):
    """Percentage errors are undefined for a group with no sales."""
    units = pairs["actual_units"].sum()
    predicted = pairs["forecast_units"].sum()
    absolute = pairs["absolute_error"].sum()
    selling_days = pairs["positive_days"].sum()
    valid = pairs["rmsse"].dropna()
    return {
        "pairs": len(pairs),
        "actual_units": units,
        "forecast_units": predicted,
        "wape_pct": 100 * absolute / units if units else np.nan,
        "bias_pct": 100 * (predicted - units) / units if units else np.nan,
        "mae": absolute / pairs["days"].sum(),
        "mean_absolute_window_error": pairs["total_error"].mean(),
        "positive_day_mae": pairs["positive_error"].sum() / selling_days if selling_days else np.nan,
        "zero_day_forecast": pairs["zero_day_forecast"].sum(),
        "mean_rmsse": valid.mean(),
        "median_rmsse": valid.median(),
        "undefined_rmsse": len(pairs) - len(valid),
        "win_pct": 100 * pairs["beats_baseline"].mean(),
        "tie_pct": 100 * pairs["ties_baseline"].mean(),
    }


def score_report(pairs, long_zero_days=28):
    """Report overlapping groups separately. Add outcome groups only after prediction."""
    records = [{"group": "overall", "value": "all", **summarize_scores(pairs)}]
    groups = pairs.copy()
    groups["cold_start"] = groups["listed_days"] == 0
    groups["long_gap"] = groups["trailing_zeros"] >= long_zero_days
    groups["zero_sales_window"] = groups["actual_units"] == 0
    for field in ["store_id", "cat_id", "volume", "frequency", "cold_start",
                  "long_gap", "recovery_group", "zero_sales_window"]:
        for label, subset in groups.groupby(field):
            records.append({"group": field, "value": label, **summarize_scores(subset)})
    return pd.DataFrame(records)
