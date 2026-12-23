
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw/extracted")

df = pd.read_csv(DATA_DIR / "orders.csv")

# Standardize city names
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

df["city_clean"] = (
    df["city"].str.strip().str.lower().map(city_map)
)

# Convert timestamps into IST
df["created_at_ist"] = pd.NaT

app_mask = df["source_system"].eq("app")
legacy_mask = df["source_system"].eq("legacy_pos")

# App timestamps are naive IST
df.loc[app_mask, "created_at_ist"] = (
    pd.to_datetime(df.loc[app_mask, "created_at"])
)

# Legacy timestamps are UTC
df.loc[legacy_mask, "created_at_ist"] = (
    pd.to_datetime(
        df.loc[legacy_mask, "created_at"], utc=True
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

print("\n========== TIMESTAMP VALIDATION ==========")

print("Missing converted timestamps:",
      df["created_at_ist"].isna().sum())

# Find repeated IDs
repeated = df[
    df.duplicated("order_id", keep=False)
].copy()

print("\nRepeated IDs:", repeated["order_id"].nunique())
print("Rows involved:", len(repeated))

# Check rows per order ID
print("\nRows per repeated order ID:")
print(repeated.groupby("order_id").size().value_counts())

# Verify normalized timestamps
timestamp_counts = (
    repeated.groupby("order_id")["created_at_ist"].nunique()
)

print("\nRepeated IDs with matching IST timestamps:",
      (timestamp_counts == 1).sum())

print("Repeated IDs with differing IST timestamps:",
      (timestamp_counts > 1).sum())

# Compare transaction details
core_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

payload_counts = (
    repeated.groupby("order_id")[core_columns]
    .nunique(dropna=False)
    .max(axis=1)
)

print("\nRepeated IDs with identical transaction details:",
      (payload_counts == 1).sum())

print("Repeated IDs with conflicting transaction details:",
      (payload_counts > 1).sum())

print("\n========== VALIDATION COMPLETE ==========")
