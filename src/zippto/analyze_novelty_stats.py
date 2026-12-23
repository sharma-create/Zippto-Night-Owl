
import pandas as pd
import statsmodels.api as sm
from pathlib import Path

DATA = Path("data/processed")
LAUNCH = pd.Timestamp("2026-09-28")

assignments = pd.read_csv(DATA / "experiment_assignment.csv")
orders = pd.read_csv(DATA / "delivered_orders.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

night = orders[
    (orders["created_at_ist"] >= LAUNCH)
    & (orders["created_at_ist"].dt.hour < 4)
].copy()

night["week"] = (
    (night["created_at_ist"] - LAUNCH).dt.days // 7
) + 1

# Customer-week order counts
weekly = (
    night.groupby(["customer_id", "week"])
    .size()
    .rename("night_orders")
    .reset_index()
)

# Include all users, including zero-order customers
weeks = range(1, 9)

grid = pd.MultiIndex.from_product(
    [assignments["customer_id"], weeks],
    names=["customer_id", "week"]
).to_frame(index=False)

grid = grid.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    validate="many_to_one"
)

grid = grid.merge(
    weekly,
    on=["customer_id", "week"],
    how="left"
)

grid["night_orders"] = grid["night_orders"].fillna(0)

grid["treated"] = (
    grid["experiment_group"] == "free_delivery"
).astype(int)

# Create week indicators and treatment-week interactions
for week in range(2, 9):
    grid[f"week_{week}"] = (grid["week"] == week).astype(int)
    grid[f"treat_week_{week}"] = (
        grid["treated"] * grid[f"week_{week}"]
    )

# Week 1 is the reference week
week_cols = [f"week_{w}" for w in range(2, 9)]
interaction_cols = [f"treat_week_{w}" for w in range(2, 9)]

X = sm.add_constant(
    grid[["treated"] + week_cols + interaction_cols]
)

# Customer-clustered standard errors
model = sm.OLS(
    grid["night_orders"],
    X
).fit(
    cov_type="cluster",
    cov_kwds={"groups": grid["customer_id"]}
)

print("\nCUSTOMER-LEVEL WEEKLY TREATMENT MODEL")
print(model.summary())

# Joint Wald test of treatment-week interactions
R = []
for col in interaction_cols:
    row = [0] * len(model.params)
    row[list(model.params.index).index(col)] = 1
    R.append(row)

print("\nTREATMENT-WEEK INTERACTION TEST")
print(model.wald_test(R, scalar=True))

grid.to_csv(
    DATA / "customer_week_night_orders.csv",
    index=False
)

print("\nSaved customer_week_night_orders.csv")
