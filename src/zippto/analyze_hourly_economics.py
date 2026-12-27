
from pathlib import Path
import json

import pandas as pd

from src.zippto.time_utils import hour_band
from src.zippto.economics_utils import (
    calculate_variable_cm,
    allocate_store_cost_per_order,
)


DATA_DIR = Path("data/processed")
RAW_DIR = Path("data/raw/extracted")
LAUNCH_DATE = pd.Timestamp("2026-09-28")


# --------------------------------------------------
# Load datasets
# --------------------------------------------------

orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "refunds.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

with open(RAW_DIR / "cost_sheet.json", encoding="utf-8") as f:
    costs = json.load(f)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])


# --------------------------------------------------
# Post-launch delivered orders
# --------------------------------------------------

orders = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

orders["hour"] = orders["created_at_ist"].dt.hour
orders["date"] = orders["created_at_ist"].dt.normalize()
orders["is_night"] = orders["hour"].between(0, 3)


# --------------------------------------------------
# Hour-band classification
# --------------------------------------------------

orders["hour_band"] = orders["hour"].apply(hour_band)


# --------------------------------------------------
# Link refunds to original delivered orders
# --------------------------------------------------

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


# --------------------------------------------------
# Merge rider costs and store details
# --------------------------------------------------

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


# --------------------------------------------------
# Revenue and provisional refund adjustment
# --------------------------------------------------

margin = costs["gross_margin_on_goods"]

orders = calculate_variable_cm(
    orders,
    gross_margin=margin,
    packaging_cost=costs["packaging_cost_per_order"],
)


# --------------------------------------------------
# Build the full store-night grid
# --------------------------------------------------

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

# Allocate fixed store-night costs using the tested helper.
# Zero-order store-nights retain their full fixed cost.
store_nights = allocate_store_cost_per_order(store_nights)


# --------------------------------------------------
# Attach store cost allocation to individual orders
# --------------------------------------------------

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

# Only night orders receive allocated store cost.
orders.loc[
    ~orders["is_night"], "store_cost_per_order"
] = 0.0

orders["contribution_margin"] = (
    orders["variable_cm"] - orders["store_cost_per_order"]
)


# --------------------------------------------------
# Zero-order store-night costs
# --------------------------------------------------

zero_nights = store_nights[
    store_nights["order_count"] == 0
]

zero_cost = zero_nights["store_cost"].sum()


# --------------------------------------------------
# Hour-band summary
# --------------------------------------------------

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

# Include zero-order store-night costs in Night CM.
summary.loc["00-04 Night", "total_cm"] -= zero_cost

summary["cm_per_order"] = (
    summary["total_cm"] / summary["orders"]
)

print("\nHOUR-BAND UNIT ECONOMICS")
print(summary.round(2).to_string())

summary.to_csv(DATA_DIR / "hourly_economics.csv")


# --------------------------------------------------
# City and hour-band economics
# --------------------------------------------------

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

# Allocate zero-order store costs to their respective cities.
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


# --------------------------------------------------
# Q7: Worst night CM per order
# --------------------------------------------------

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


# --------------------------------------------------
# Store-night audit
# --------------------------------------------------

print("\nSTORE-NIGHT AUDIT")
print("Expected store-nights:", len(store_nights))
print("Zero-order store-nights:", len(zero_nights))
print("Zero-order store cost:", round(zero_cost, 2))
print(
    "Total fixed store cost:",
    round(store_nights["store_cost"].sum(), 2)
)

print("\nRefund adjustment: 22% of refunded GMV.")
print("This is a provisional accounting assumption.")


# --------------------------------------------------
# Official competition reporting: Day vs Night
# --------------------------------------------------
# Night = 00:00–03:59 IST
# Day = all remaining hours

orders["official_period"] = orders["is_night"].map({
    True: "Night",
    False: "Day"
})

official_summary = orders.groupby("official_period").agg(
    orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    store_cost=("store_cost_per_order", "sum"),
    total_cm=("contribution_margin", "sum")
)

official_summary["packaging_cost"] = (
    official_summary["orders"]
    * costs["packaging_cost_per_order"]
)

# Include fixed costs from zero-order night store-nights.
official_summary.loc["Night", "total_cm"] -= zero_cost

official_summary["cm_per_order"] = (
    official_summary["total_cm"]
    / official_summary["orders"]
)

print("\nOFFICIAL COMPETITION UNIT ECONOMICS: DAY VS NIGHT")
print(official_summary.round(2).to_string())

official_summary.to_csv(
    DATA_DIR / "official_day_night_economics.csv"
)
