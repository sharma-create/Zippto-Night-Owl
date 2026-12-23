
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/processed")

orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "refunds.csv")
customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
assignments = pd.read_csv(DATA_DIR / "experiment_assignment.csv")

print("=" * 55)
print("ZIPPTO CLEANED DATA VALIDATION")
print("=" * 55)

# 1. Check duplicate order IDs
print("\n1. DUPLICATE ORDER IDs")
print("Duplicates:", orders["order_id"].duplicated().sum())

# 2. Check delivered order statuses
print("\n2. DELIVERED ORDER STATUSES")
print(orders["status"].value_counts(dropna=False))

# 3. Check city distribution
print("\n3. CITY DISTRIBUTION")
print(orders["city"].value_counts(dropna=False))

# 4. Check timestamp range
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)

print("\n4. ORDER DATE RANGE")
print("Minimum:", orders["created_at_ist"].min())
print("Maximum:", orders["created_at_ist"].max())
print("Missing timestamps:", orders["created_at_ist"].isna().sum())

# 5. Check refund links
refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

print("\n5. REFUND LINK VALIDATION")
print(
    "Refunds linked to delivered orders:",
    refunds["original_order_id"].isin(orders["order_id"]).sum()
)
print("Total refunds:", len(refunds))

# 6. Experiment assignment
print("\n6. EXPERIMENT GROUPS")
print(assignments["experiment_group"].value_counts(dropna=False))

print("\n7. DIMENSION ROW COUNTS")
print("Customers:", len(customers))
print("Stores:", len(stores))
print("Assignments:", len(assignments))

print("\nVALIDATION COMPLETED")
