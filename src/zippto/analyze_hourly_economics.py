
from pathlib import Path
import pandas as pd
import json

DATA_DIR = Path("data/processed")
RAW_DIR = Path("data/raw/extracted")
LAUNCH_DATE = pd.Timestamp("2026-09-28")

# Load datasets
orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "refunds.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

with open(RAW_DIR / "cost_sheet.json") as f:
    costs = json.load(f)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])

# Post-launch delivered orders
orders = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

orders["hour"] = orders["created_at_ist"].dt.hour
orders["date"] = orders["created_at_ist"].dt.normalize()
orders["is_night"] = orders["hour"].between(0, 3)

# Hour bands
def hour_band(hour):
    if 0 <= hour < 4:
        return "00-04 Night"
    elif 4 <= hour < 6:
        return "04-06 Early Morning"
    elif 6 <= hour < 22:
        return "06-22 Day"
    return "22-24 Late Night"

orders["hour_band"] = orders["hour"].apply(hour_band)

# Link refunds to original delivered orders
refunds["original_order_id"] = (
    refunds["order_id"].astype(str)
    .str.replace(r"-R$", "", regex=True)
)

originals = orders[["order_id"]].rename(
    columns={"order_id": "original_order_id"}
)

refund_links = refunds.merge(
    originals,
    on="original_order_id",
    how="inner",
    validate="one_to_one"
)

refund_amounts = (
    refund_links.groupby("original_order_id")["gmv"]
    .sum()
    .abs()
)

orders["refunded_gmv"] = (
    orders["order_id"].map(refund_amounts).fillna(0)
)

# Merge rider costs and store details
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
    raise ValueError("Missing rider cost.")

if (orders["city_order"] != orders["city_store"]).any():
    raise ValueError("Order/store city mismatch.")

# Revenue and provisional refund adjustment
margin = costs["gross_margin_on_goods"]

orders["gross_revenue"] = (
    margin * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["refund_adjustment"] = (
    margin * orders["refunded_gmv"]
)

orders["net_revenue"] = (
    orders["gross_revenue"] - orders["refund_adjustment"]
)

orders["variable_cm"] = (
    orders["net_revenue"]
    - costs["packaging_cost_per_order"]
    - orders["rider_cost_per_order"]
)

# Full store-night grid
night_stores = stores[
    stores["night_enabled"].astype(str).str.lower()
    .isin(["true", "1"])
][["store_id", "city"]].copy()

night_dates = pd.date_range(
    orders.loc[orders["is_night"], "date"].min(),
    orders.loc[orders["is_night"], "date"].max(),
    freq="D"
)

store_nights = night_stores.assign(_key=1).merge(
    pd.DataFrame({"date": night_dates, "_key": 1}),
    on="_key"
).drop(columns="_key")

night_counts = (
    orders[orders["is_night"]]
    .groupby(["store_id", "date"])
    .size()
    .rename("order_count")
    .reset_index()
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "date"],
    how="left"
)

store_nights["order_count"] = (
    store_nights["order_count"].fillna(0).astype(int)
)

store_nights["store_cost"] = (
    costs["night_store_cost_per_store_per_night_inr"]
)

store_nights["store_cost_per_order"] = 0.0
active = store_nights["order_count"] > 0

store_nights.loc[active, "store_cost_per_order"] = (
    store_nights.loc[active, "store_cost"]
    / store_nights.loc[active, "order_count"]
)

orders = orders.merge(
    store_nights[
        ["store_id", "date", "store_cost_per_order"]
    ],
    on=["store_id", "date"],
    how="left",
    validate="many_to_one"
)

orders["store_cost_per_order"] = (
    orders["store_cost_per_order"].fillna(0)
)

# Only night orders receive allocated store cost
orders.loc[
    ~orders["is_night"], "store_cost_per_order"
] = 0.0

orders["contribution_margin"] = (
    orders["variable_cm"] - orders["store_cost_per_order"]
)

# Zero-order store-night costs are still part of night CM
zero_nights = store_nights[
    store_nights["order_count"] == 0
]

zero_cost = zero_nights["store_cost"].sum()

# Hour-band summary
summary = orders.groupby("hour_band").agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    store_cost=("store_cost_per_order", "sum"),
    total_cm=("contribution_margin", "sum")
)

summary["packaging_cost"] = (
    summary["orders"] * costs["packaging_cost_per_order"]
)

summary.loc["00-04 Night", "total_cm"] -= zero_cost

summary["cm_per_order"] = (
    summary["total_cm"] / summary["orders"]
)

print("\nHOUR-BAND UNIT ECONOMICS")
print(summary.round(2).to_string())

summary.to_csv(DATA_DIR / "hourly_economics.csv")

# City and hour-band economics
city_summary = orders.groupby(
    ["city_order", "hour_band"]
).agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    store_cost=("store_cost_per_order", "sum"),
    total_cm=("contribution_margin", "sum")
).reset_index()

city_summary["packaging_cost"] = (
    city_summary["orders"] * costs["packaging_cost_per_order"]
)

# Allocate zero-order store costs to their respective city
zero_cost_city = (
    zero_nights.groupby("city")["store_cost"].sum()
)

night_mask = city_summary["hour_band"] == "00-04 Night"

city_summary.loc[night_mask, "zero_order_store_cost"] = (
    city_summary.loc[night_mask, "city_order"]
    .map(zero_cost_city).fillna(0)
)

city_summary["zero_order_store_cost"] = (
    city_summary["zero_order_store_cost"].fillna(0)
)

city_summary["total_cm"] -= (
    city_summary["zero_order_store_cost"]
)

city_summary["cm_per_order"] = (
    city_summary["total_cm"] / city_summary["orders"]
)

print("\nCITY-WISE HOUR-BAND ECONOMICS")
print(city_summary.round(2).to_string(index=False))

city_summary.to_csv(
    DATA_DIR / "city_hourly_economics.csv",
    index=False
)

# Q7: worst night CM per order
night_city = city_summary[
    city_summary["hour_band"] == "00-04 Night"
].sort_values("cm_per_order")

print("\nCITY WITH MOST NEGATIVE NIGHT CM PER ORDER")
print(
    night_city[
        ["city_order", "orders", "total_cm", "cm_per_order"]
    ].to_string(index=False)
)

if not night_city.empty:
    print(
        "\nMost negative city:",
        night_city.iloc[0]["city_order"]
    )

print("\nSTORE-NIGHT AUDIT")
print("Expected store-nights:", len(store_nights))
print("Zero-order store-nights:", len(zero_nights))
print("Zero-order store cost:", round(zero_cost, 2))
print("Total fixed store cost:", round(store_nights["store_cost"].sum(), 2))

print("\nRefund adjustment: 22% of refunded GMV.")
print("This is a provisional accounting assumption.")
