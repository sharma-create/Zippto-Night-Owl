
import pandas as pd
from pathlib import Path

DATA = Path("data/processed")
LAUNCH = pd.Timestamp("2026-09-28")

assignments = pd.read_csv(DATA / "experiment_assignment.csv")
orders = pd.read_csv(DATA / "delivered_orders.csv")

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])

night = orders[
    (orders["created_at_ist"] >= LAUNCH)
    & (orders["created_at_ist"].dt.hour < 4)
].copy()

night = night.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    validate="many_to_one"
)

# Weeks since launch: launch week = Week 1
night["week"] = (
    ((night["created_at_ist"] - LAUNCH).dt.days // 7) + 1
)

# Include all assigned users in every week
weeks = range(1, 9)

grid = pd.MultiIndex.from_product(
    [
        assignments["customer_id"],
        weeks
    ],
    names=["customer_id", "week"]
).to_frame(index=False)

grid = grid.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    validate="many_to_one"
)

weekly_orders = (
    night.groupby(["customer_id", "week"])
    .size()
    .rename("night_orders")
    .reset_index()
)

grid = grid.merge(
    weekly_orders,
    on=["customer_id", "week"],
    how="left"
)

grid["night_orders"] = grid["night_orders"].fillna(0)

# Group-level weekly results
result = grid.groupby(
    ["week", "experiment_group"]
).agg(
    assigned_users=("customer_id", "nunique"),
    total_night_orders=("night_orders", "sum"),
    avg_night_orders_per_user=("night_orders", "mean")
).reset_index()

pivot = result.pivot(
    index="week",
    columns="experiment_group",
    values="avg_night_orders_per_user"
)

pivot["absolute_difference"] = (
    pivot["free_delivery"] - pivot["control"]
)

pivot["relative_lift_pct"] = (
    pivot["absolute_difference"] / pivot["control"] * 100
)

print("\nWEEKLY NIGHT ORDER FREQUENCY")
print(pivot.round(4).to_string())

result.to_csv(
    DATA / "weekly_experiment_novelty.csv",
    index=False
)

pivot.to_csv(
    DATA / "weekly_experiment_lift.csv"
)

print("\nSaved weekly novelty analysis files.")
