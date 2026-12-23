
from pathlib import Path
import json
import pandas as pd

DATA_DIR = Path("data/processed")
RAW_DIR = Path("data/raw/extracted")
LAUNCH_DATE = pd.Timestamp("2026-09-28")

# Load data
orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "refunds.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

with open(RAW_DIR / "cost_sheet.json") as f:
    costs = json.load(f)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
refunds["gmv"] = pd.to_numeric(refunds["gmv"], errors="raise")

# Post-launch delivered orders
orders = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

orders["hour"] = orders["created_at_ist"].dt.hour
orders["is_night"] = orders["hour"].between(0, 3)
orders["order_date"] = orders["created_at_ist"].dt.normalize()

# Link refunds to original orders
refunds["original_order_id"] = (
    refunds["order_id"].astype(str)
    .str.replace(r"-R$", "", regex=True)
)

originals = orders[
    ["order_id", "created_at_ist", "is_night"]
].rename(columns={
    "order_id": "original_order_id",
    "created_at_ist": "original_created_at_ist",
    "is_night": "original_is_night"
})

refund_links = refunds.merge(
    originals,
    on="original_order_id",
    how="inner",
    validate="many_to_one"
)

refund_adjustment = (
    refund_links.groupby("original_order_id")["gmv"]
    .sum().abs()
)

orders["refunded_gmv"] = (
    orders["order_id"].map(refund_adjustment).fillna(0)
)

# Merge rider cost and store details
orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

orders = orders.merge(
    stores[["store_id", "city", "night_enabled"]],
    on="store_id",
    how="left",
    suffixes=("_order", "_store"),
    validate="many_to_one"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more orders.")

if (orders["city_order"] != orders["city_store"]).any():
    raise ValueError("Order city and store city do not match.")

# Revenue and refund adjustment
margin = costs["gross_margin_on_goods"]

orders["gross_net_revenue"] = (
    margin * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

# Provisional assumption: refunds reverse goods gross margin only.
orders["refund_revenue_adjustment"] = (
    margin * orders["refunded_gmv"]
)

orders["net_revenue"] = (
    orders["gross_net_revenue"]
    - orders["refund_revenue_adjustment"]
)

orders["variable_cm"] = (
    orders["net_revenue"]
    - costs["packaging_cost_per_order"]
    - orders["rider_cost_per_order"]
)

# Full store-night grid, including zero-order nights
night_stores = stores[
    stores["night_enabled"].astype(str).str.lower()
    .isin(["true", "1"])
][["store_id", "city"]].copy()

night_dates = pd.date_range(
    orders.loc[orders["is_night"], "order_date"].min(),
    orders.loc[orders["is_night"], "order_date"].max(),
    freq="D"
)

store_nights = night_stores.assign(_key=1).merge(
    pd.DataFrame({"order_date": night_dates, "_key": 1}),
    on="_key"
).drop(columns="_key")

night_counts = (
    orders[orders["is_night"]]
    .groupby(["store_id", "order_date"])
    .size()
    .rename("order_count")
    .reset_index()
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["order_count"] = (
    store_nights["order_count"].fillna(0).astype(int)
)

store_nights["store_cost"] = (
    costs["night_store_cost_per_store_per_night_inr"]
)

zero_order_nights = store_nights[
    store_nights["order_count"] == 0
]

# Allocate store-night cost across orders.
# Zero-order store-night costs remain unallocated and are
# still included in total night contribution margin.
store_nights["store_cost_per_order"] = 0.0

active = store_nights["order_count"] > 0
store_nights.loc[active, "store_cost_per_order"] = (
    store_nights.loc[active, "store_cost"]
    / store_nights.loc[active, "order_count"]
)

allocation = store_nights[
    ["store_id", "order_date", "store_cost_per_order"]
]

orders = orders.merge(
    allocation,
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

# Store costs apply only to night orders.
orders.loc[~orders["is_night"], "store_cost_per_order"] = 0.0

orders["store_cost_per_order"] = (
    orders["store_cost_per_order"].fillna(0)
)

orders["store_cost_per_order"] = (
    orders["store_cost_per_order"].fillna(0)
)

# Total CM includes zero-order store-night costs
orders["contribution_margin"] = (
    orders["variable_cm"] - orders["store_cost_per_order"]
)

zero_order_store_cost = zero_order_nights["store_cost"].sum()

# Night/day summary
summary = orders.groupby("is_night").agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    variable_cm=("variable_cm", "sum"),
    allocated_store_cost=("store_cost_per_order", "sum"),
    total_cm=("contribution_margin", "sum")
)

summary.loc[True, "total_cm"] -= zero_order_store_cost
summary["cm_per_order"] = summary["total_cm"] / summary["orders"]

summary.index = summary.index.map({
    True: "Night",
    False: "Day"
})

# City-level summary
city_summary = orders.groupby("city_order").agg(
    orders=("order_id", "count"),
    total_cm=("contribution_margin", "sum")
)

night_zero_cost_by_city = (
    zero_order_nights.groupby("city")["store_cost"].sum()
)

city_summary["zero_order_store_cost"] = (
    night_zero_cost_by_city.reindex(city_summary.index).fillna(0)
)

city_summary["total_cm"] -= city_summary["zero_order_store_cost"]
city_summary["cm_per_order"] = (
    city_summary["total_cm"] / city_summary["orders"]
)

# Export
summary.to_csv(DATA_DIR / "contribution_margin_summary.csv")
city_summary.to_csv(DATA_DIR / "contribution_margin_by_city.csv")
store_nights.to_csv(DATA_DIR / "store_night_cost_audit.csv")

print("\nCONTRIBUTION MARGIN: NIGHT VS DAY")
print(summary.round(2))

print("\nCONTRIBUTION MARGIN BY CITY")
print(city_summary.round(2))

print("\nSTORE-NIGHT AUDIT")
print("Expected store-nights:", len(store_nights))
print("Zero-order store-nights:", len(zero_order_nights))
print("Zero-order store cost:", round(zero_order_store_cost, 2))
print("Total fixed store cost:", round(store_nights["store_cost"].sum(), 2))

print("\nRefund treatment: 22% of refunded GMV deducted from goods gross-margin contribution.")
print("This is a provisional accounting assumption requiring confirmation.")
