
import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw/extracted")

orders = pd.read_csv(DATA_DIR / "orders.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")

print("\n========== 1. DUPLICATE INVESTIGATION ==========")

duplicates = orders[
    orders.duplicated("order_id", keep=False)
].sort_values("order_id")

print("Rows belonging to repeated IDs:", len(duplicates))
print("Repeated IDs:", duplicates["order_id"].nunique())

print("\nRepeated IDs by status:")
print(pd.crosstab(duplicates["status"], duplicates["is_test"]))

print("\nFirst 20 repeated order IDs:")
print(
    duplicates[
        ["order_id", "status", "gmv", "created_at", "is_test"]
    ].head(40).to_string(index=False)
)

print("\n========== 2. EXACT DUPLICATES ==========")

exact = orders[orders.duplicated(keep=False)]

print("Rows involved in exact duplicate groups:", len(exact))
print("Exact duplicate rows after first occurrence:",
      orders.duplicated().sum())

print("\n========== 3. TEST ORDER INVESTIGATION ==========")

orphan_mask = ~orders["customer_id"].isin(
    customers["customer_id"]
)

print(pd.crosstab(
    orders["is_test"],
    orphan_mask,
    rownames=["Is test"],
    colnames=["Orphan customer"]
))

print("\nOrphan records that are not test orders:")
print(
    orders[orphan_mask & (orders["is_test"] == False)].shape[0]
)

print("\nTest records with valid customers:")
print(
    orders[(orders["is_test"] == True) & (~orphan_mask)].shape[0]
)

print("\n========== 4. TIMESTAMP BY SOURCE AND STATUS ==========")

orders["has_utc_suffix"] = (
    orders["created_at"].astype("string")
    .str.endswith("Z", na=False)
)

print(pd.crosstab(
    [orders["source_system"], orders["status"]],
    orders["has_utc_suffix"]
))

print("\n========== 5. REFUND LINKAGE ==========")

refunds = orders[orders["status"] == "REFUNDED"].copy()

refunds["original_order_id"] = (
    refunds["order_id"].str.replace(r"-R$", "", regex=True)
)

original_ids = set(
    orders.loc[
        orders["status"] != "REFUNDED", "order_id"
    ]
)

refunds["original_exists"] = (
    refunds["original_order_id"].isin(original_ids)
)

print("Refund rows:", len(refunds))
print("Refunds with matching original order:",
      refunds["original_exists"].sum())
print("Refunds without matching original order:",
      (~refunds["original_exists"]).sum())

print("\nRefund linkage examples:")
print(
    refunds[
        ["order_id", "original_order_id", "original_exists"]
    ].head(15).to_string(index=False)
)

print("\n========== 6. MISSING DELIVERY TIMES ==========")

print(pd.crosstab(
    orders["status"],
    orders["delivered_minutes"].isna()
))

print("\n========== 7. FINANCIAL DATA CHECK ==========")

for col in ["gmv", "discount", "delivery_fee"]:
    orders[col] = pd.to_numeric(orders[col], errors="coerce")

print("Negative discounts:", (orders["discount"] < 0).sum())
print("Negative delivery fees:", (orders["delivery_fee"] < 0).sum())
print("Zero GMV:", (orders["gmv"] == 0).sum())

print("\n========== DETAILED AUDIT COMPLETE ==========")
