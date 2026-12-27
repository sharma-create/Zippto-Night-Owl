
import pandas as pd
import json
from pathlib import Path

RAW = Path("data/raw/extracted")
OUTPUT = Path("data/processed")

OUTPUT.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("ZIPPTO DATA CLEANING PIPELINE")
print("=" * 60)

# Load raw data
orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
assignments = pd.read_csv(RAW / "experiment_assignment.csv")

raw_count = len(orders)

# 1. Standardize timestamps
app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

orders["created_at_ist"] = pd.NaT

orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[legacy_mask, "created_at"],
        utc=True,
        errors="coerce"
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

if orders["created_at_ist"].isna().any():
    raise ValueError("Some timestamps could not be converted.")

# 2. Standardize cities
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

for df in [orders, customers, stores, riders]:
    normalized_city = (
        df["city"].astype("string").str.strip().str.lower()
    )

    unmapped_cities = normalized_city[
        normalized_city.notna() & ~normalized_city.isin(city_map)
    ].unique()

    if len(unmapped_cities) > 0:
        raise ValueError(
            f"Unmapped city values found: {unmapped_cities.tolist()}"
        )

    if normalized_city.isna().any():
        raise ValueError("Missing city values found.")

    df["city"] = normalized_city.map(city_map)

# 3. Identify duplicates after timezone normalization
duplicate_mask = orders.duplicated(
    subset=["order_id"],
    keep="first"
)

duplicate_count = int(duplicate_mask.sum())

# Ensure duplicate records have identical business details
business_fields = [
    "customer_id", "store_id", "rider_id", "city",
    "status", "gmv", "discount", "delivery_fee",
    "promo_code", "promised_minutes",
    "delivered_minutes", "is_test"
]

for column in business_fields:
    if (orders.groupby("order_id")[column]
            .nunique(dropna=False).gt(1).any()):
        raise ValueError(
            f"Conflicting duplicate values in {column}"
        )

if (orders.groupby("order_id")["created_at_ist"]
        .nunique(dropna=False).gt(1).any()):
    raise ValueError("Conflicting duplicate timestamps.")
# Keep one copy of each transaction
orders = orders.loc[~duplicate_mask].copy()

# 4. Remove test orders
test_count = int(orders["is_test"].sum())
orders = orders.loc[~orders["is_test"]].copy()

# 5. Convert financial columns
for column in ["gmv", "discount", "delivery_fee",
               "promised_minutes", "delivered_minutes"]:
    orders[column] = pd.to_numeric(
        orders[column], errors="coerce"
    )

# 6. Separate delivered transactions and refunds
delivered = orders[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

if not refunds["original_order_id"].isin(
    delivered["order_id"]
).all():
    raise ValueError("Unmatched refund transaction found.")

# 7. Save processed datasets
delivered.to_csv(
    OUTPUT / "delivered_orders.csv", index=False
)

refunds.to_csv(
    OUTPUT / "refunds.csv", index=False
)

orders.to_csv(
    OUTPUT / "cleaned_transactions.csv", index=False
)

customers.to_csv(
    OUTPUT / "customers.csv", index=False
)

stores.to_csv(
    OUTPUT / "stores.csv", index=False
)

riders.to_csv(
    OUTPUT / "riders.csv", index=False
)

assignments.to_csv(
    OUTPUT / "experiment_assignment.csv", index=False
)

# 8. Produce cleaning summary
summary = {
    "raw_rows": raw_count,
    "duplicate_rows_removed": duplicate_count,
    "test_orders_removed": test_count,
    "remaining_transaction_rows": len(orders),
    "delivered_orders": len(delivered),
    "refund_rows": len(refunds),
    "cancelled_orders": int(
        (orders["status"] == "CANCELLED").sum()
    ),
    "utc_rows_converted": int(legacy_mask.sum())
}

with open(OUTPUT / "cleaning_summary.json", "w") as f:
    json.dump(summary, f, indent=4)

print("\nCLEANING SUMMARY")
print(json.dumps(summary, indent=4))

print("\nCleaning pipeline completed.")
