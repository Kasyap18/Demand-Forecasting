"""Save the same charts for the report and the notebook."""

import matplotlib.pyplot as plt
import pandas as pd


def save_charts(tables, weekly, folder):
    folder.mkdir(parents=True, exist_ok=True)
    daily = tables["daily"]
    dates = pd.to_datetime(daily["date"])
    blue = "#22577a"
    green = "#008674"
    orange = "#c45722"

    fig, (trend, bars) = plt.subplots(1, 2, figsize=(11, 4), width_ratios=[1.6, 1],
                                      layout="constrained")
    trend.plot(dates, daily["units"].rolling(28).mean(), color=blue)
    trend.set(title="Daily sales averaged over 28 days", ylabel="Units across all stores")
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    rates = tables["weekday"].set_index("weekday").loc[order, "units_per_day"]
    bars.bar([day[:3] for day in order], rates, color=[blue] * 5 + [green] * 2)
    bars.set(title="Sales by weekday", ylabel="Units per listed item-store-day")
    for axis in (trend, bars):
        axis.spines[["top", "right"]].set_visible(False)
        axis.set_axisbelow(True)
        axis.grid(axis="y", alpha=0.2)
    fig.savefig(folder / "sales.png", dpi=140)
    plt.close(fig)

    # Show a real example with a large price movement, alongside all changes.
    changes = tables["price_changes"]
    if changes.empty:
        key = weekly.index[0]
    else:
        example = changes.iloc[0]
        key = (example["store_id"], example["item_id"])
    week_dates = dates[~daily["wm_yr_wk"].duplicated()]
    fig, (line, hist) = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    line.step(week_dates, weekly.loc[key], where="post", color=green)
    line.set(title=f"Weekly price of {key[1]} at {key[0]}", ylabel="Selling price ($)")
    line.tick_params(axis="x", rotation=25)
    bands = pd.cut(changes["change_pct"], [-101, 0, 100, 500, 1000, float("inf")],
                   right=False, labels=["Decrease", "Up <100%", "Up 100 to <500%",
                                        "Up 500 to <1,000%", "Up 1,000% or more"])
    counts = bands.value_counts(sort=False)
    bars = hist.barh(counts.index.astype(str), counts, color=orange)
    hist.bar_label(bars, padding=4)
    hist.invert_yaxis()
    hist.margins(x=0.18)
    hist.set(title="Flagged weekly price changes", xlabel="Number of changes")
    for axis in (line, hist):
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(folder / "prices.png", dpi=140)
    plt.close(fig)

    quiet = tables["quiet_pairs"]
    sales_days = quiet["max_selling_days_after"]
    counts = [
        len(quiet), int((sales_days >= 1).sum()),
        int((sales_days >= 7).sum()), int((sales_days >= 14).sum()),
    ]
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4), layout="constrained")
    bars = left.barh(["All quiet pairs", "1+ day", "7+ days", "14+ days"], counts,
                     color=[blue, green, green, green])
    left.bar_label(bars, padding=4)
    left.set(title="Sales after a previous gap", xlabel="Pairs selling on at least this many of the next 28 days")

    changed = tables["volume_changes"]
    moves = (changed["volume"] + " to " + changed["revised_volume"]).value_counts()
    bars = right.barh(moves.index, moves.values, color=orange)
    right.bar_label(bars, padding=4)
    right.set(title="Volume changes after excluding price swings",
              xlabel=f"Pairs changing group out of {len(tables['price_sensitivity']):,} affected")
    for axis in (left, right):
        axis.invert_yaxis()
        axis.margins(x=0.20)
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(folder / "review.png", dpi=140)
    plt.close(fig)
