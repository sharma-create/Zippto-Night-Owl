
from pathlib import Path

import pandas as pd

DATA = Path("data/processed")

LAUNCH_DATE = pd.Timestamp("2026-09-28")
NIGHT_STORE_COST = 2300
PACKAGING_COST = 7
GROSS_MARGIN = 0.22

# Load data
orders = pd.read_csv(DATA / "delivered_orders.csv")
refunds = pd.read_csv(DATA / "refunds.csv")
assignments = pd.read_csv(DATA / "experiment_assignment.csv")
stores = pd.read_csv(DATA / "stores.csv")
rider_costs = pd.read_csv("data/raw/extracted/cost_rider_by_hour.csv")

# Parse timestamps
orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
refunds["created_at_ist"] = pd.to_datetime(refunds["created_at_ist"])

# Keep post-launch delivered orders
orders = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

# Identify night orders: 00:00 to 03:59
orders["hour"] = orders["created_at_ist"].dt.hour
orders["is_night"] = orders["hour"].between(0, 3)
orders["order_date"] = orders["created_at_ist"].dt.date

# Attach experiment groups
orders = orders.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# Attach rider costs
orders = orders.merge(
    rider_costs[["hour", "rider_cost_per_order"]],
    on="hour",
    how="left",
    validate="many_to_one"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more order hours.")

# Revenue before refund adjustment
orders["net_revenue_before_refund"] = (
    GROSS_MARGIN * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

# Refund adjustment: provisional assumption
refunds["original_order_id"] = refunds["original_order_id"].astype(str)

refunds = refunds.merge(
    orders[["order_id", "experiment_group", "is_night"]],
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original")
)

refunds["refund_adjustment"] = (
    GROSS_MARGIN * refunds["gmv"].abs()
)

refund_by_order = (
    refunds.groupby("original_order_id")["refund_adjustment"]
    .sum()
)

orders["refund_adjustment"] = (
    orders["order_id"].map(refund_by_order).fillna(0)
)

# Variable contribution margin
orders["variable_cm"] = (
    orders["net_revenue_before_refund"]
    - orders["refund_adjustment"]
    - orders["rider_cost_per_order"]
    - PACKAGING_COST
)

# Allocate full store-night fixed costs between experiment groups
night_orders = orders[orders["is_night"]].copy()

store_night = (
    night_orders.groupby(
        ["store_id", "order_date", "experiment_group"]
    )
    .size()
    .rename("group_orders")
    .reset_index()
)

store_night["total_store_night_orders"] = (
    store_night.groupby(["store_id", "order_date"])["group_orders"]
    .transform("sum")
)

store_night["allocated_store_cost"] = (
    NIGHT_STORE_COST
    * store_night["group_orders"]
    / store_night["total_store_night_orders"]
)

# Summarize variable margin by group
summary = orders.groupby("experiment_group").agg(
    delivered_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_discount=("discount", "sum"),
    net_revenue_before_refund=("net_revenue_before_refund", "sum"),
    refund_adjustment=("refund_adjustment", "sum"),
    variable_cm=("variable_cm", "sum"),
).reset_index()

# Add allocated night store costs
store_costs = (
    store_night.groupby("experiment_group")["allocated_store_cost"]
    .sum()
)

summary["allocated_store_cost"] = (
    summary["experiment_group"].map(store_costs).fillna(0)
)

summary["total_cm"] = (
    summary["variable_cm"] - summary["allocated_store_cost"]
)

# Count all assigned users, including users with zero orders
user_counts = assignments.groupby("experiment_group")[
    "customer_id"
].nunique()

summary["assigned_users"] = (
    summary["experiment_group"].map(user_counts)
)

summary["cm_per_assigned_user"] = (
    summary["total_cm"] / summary["assigned_users"]
)

summary["cm_per_order"] = (
    summary["total_cm"] / summary["delivered_orders"]
)

# Night-only summary
night_summary = orders[orders["is_night"]].groupby(
    "experiment_group"
).agg(
    night_orders=("order_id", "count"),
    night_variable_cm=("variable_cm", "sum"),
).reset_index()

night_store_costs = (
    store_night.groupby("experiment_group")["allocated_store_cost"]
    .sum()
)

night_summary["allocated_store_cost"] = (
    night_summary["experiment_group"]
    .map(night_store_costs)
    .fillna(0)
)

night_summary["night_total_cm"] = (
    night_summary["night_variable_cm"]
    - night_summary["allocated_store_cost"]
)

night_summary["night_cm_per_order"] = (
    night_summary["night_total_cm"]
    / night_summary["night_orders"]
)

night_summary["night_cm_per_assigned_user"] = (
    night_summary["night_total_cm"]
    / night_summary["experiment_group"].map(user_counts)
)

# Save results
summary.to_csv(DATA / "experiment_margin_summary.csv", index=False)
night_summary.to_csv(DATA / "experiment_night_margin_summary.csv", index=False)
store_night.to_csv(DATA / "experiment_store_cost_allocation.csv", index=False)

# Validation
print("\nOVERALL CONTRIBUTION MARGIN")
print(summary.to_string(index=False))

print("\nNIGHT CONTRIBUTION MARGIN")
print(night_summary.to_string(index=False))

print("\nSTORE COST ALLOCATION VALIDATION")
print("Total allocated:", round(store_night["allocated_store_cost"].sum(), 2))
print("Expected from active store-nights:",
      round(
          store_night[["store_id", "order_date"]]
          .drop_duplicates()
          .shape[0] * NIGHT_STORE_COST,
          2
      ))

print("\nSAVED:")
print("data/processed/experiment_margin_summary.csv")
print("data/processed/experiment_night_margin_summary.csv")
print("data/processed/experiment_store_cost_allocation.csv")
