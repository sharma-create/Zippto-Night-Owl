
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw/extracted")

orders = pd.read_csv(DATA_DIR / "orders.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")
assignments = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")

print("\n========== 1. BASIC DATA QUALITY ==========")

print("Order rows:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Duplicate order IDs:",
      orders["order_id"].duplicated().sum())

print("Exact duplicate rows:",
      orders.duplicated().sum())

print("\n========== 2. ORDER STATUS ==========")
print(orders["status"].value_counts(dropna=False))

print("\n========== 3. TEST ORDERS ==========")
print(orders["is_test"].value_counts(dropna=False))

print("\n========== 4. SOURCE SYSTEM ==========")
print(orders["source_system"].value_counts(dropna=False))

print("\n========== 5. TIMESTAMP FORMATS ==========")

timestamps = orders["created_at"].astype("string")

print("UTC Z suffix:",
      timestamps.str.endswith("Z", na=False).sum())

print("Explicit timezone offsets:",
      timestamps.str.contains(
          r"[+-]\d{2}:\d{2}$", regex=True, na=False
      ).sum())

print("Naive timestamps:",
      timestamps.notna().sum()
      - timestamps.str.contains(
          r"(Z|[+-]\d{2}:\d{2})$", regex=True, na=False
      ).sum())

print("\nTimestamp examples by source system:")

for source, group in orders.groupby("source_system"):
    print(f"\n{source}")
    print(group["created_at"].head(5).to_list())

print("\n========== 6. CITY SPELLINGS ==========")

print("\nOrder cities:")
print(orders["city"].value_counts(dropna=False))

print("\nCustomer cities:")
print(customers["city"].value_counts(dropna=False))

print("\nStore cities:")
print(stores["city"].value_counts(dropna=False))

print("\nRider cities:")
print(riders["city"].value_counts(dropna=False))

print("\n========== 7. REFUND INVESTIGATION ==========")

print("Refund rows:")
print(orders[orders["status"] == "REFUNDED"].shape[0])

print("Negative GMV rows:")
print((orders["gmv"] < 0).sum())

print("Negative GMV by status:")
print(
    orders.groupby("status")["gmv"]
    .apply(lambda x: (x < 0).sum())
)

print("\nRefund examples:")
print(
    orders.loc[
        orders["status"] == "REFUNDED",
        ["order_id", "status", "gmv", "city", "created_at"]
    ].head(10).to_string(index=False)
)

print("\n========== 8. NULL VALUES ==========")
print(orders.isnull().sum())

print("\n========== 9. KEY INTEGRITY ==========")

print("Duplicate customer IDs:",
      customers["customer_id"].duplicated().sum())

print("Duplicate assignments:",
      assignments["customer_id"].duplicated().sum())

print("Duplicate store IDs:",
      stores["store_id"].duplicated().sum())

print("Duplicate rider IDs:",
      riders["rider_id"].duplicated().sum())

print("\nOrphan customer references:",
      (~orders["customer_id"].isin(
          customers["customer_id"]
      )).sum())

print("Orphan store references:",
      (~orders["store_id"].isin(
          stores["store_id"]
      )).sum())

print("Orphan rider references:",
      (~orders["rider_id"].isin(
          riders["rider_id"]
      )).sum())

print("\n========== 10. EXPERIMENT ASSIGNMENT ==========")
print(assignments["experiment_group"].value_counts())

print("\n========== AUDIT COMPLETE ==========")
