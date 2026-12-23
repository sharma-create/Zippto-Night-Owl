
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/processed")

orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "refunds.csv")

# Convert timestamps
orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
refunds["created_at_ist"] = pd.to_datetime(refunds["created_at_ist"])

# Competition dates
LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00")

# Night = 00:00 to before 04:00 IST
orders["hour"] = orders["created_at_ist"].dt.hour
orders["is_night"] = orders["hour"].between(0, 3)

# Post-launch orders
post = orders[orders["created_at_ist"] >= LAUNCH_DATE].copy()

# GMV after discounts and linked refunds
post["net_gmv"] = post["gmv"] - post["discount"]

# 1. Total delivered orders
print("\n1. TOTAL CLEANED DELIVERED ORDERS")
print(f"{len(orders):,}")

# 2. Net GMV by city
print("\n2. POST-LAUNCH NET GMV BY CITY")
print(
    post.groupby("city")["net_gmv"]
    .sum()
    .sort_values(ascending=False)
)

# 3. Night order share
print("\n3. NIGHT ORDER SHARE")
print(f"{post['is_night'].mean() * 100:.2f}%")

# 4. Night vs day AOV
print("\n4. NIGHT VS DAY AOV")
print(
    post.groupby("is_night")["net_gmv"]
    .mean()
    .rename(index={True: "Night", False: "Day"})
)

# 5. On-time delivery percentage
post["is_on_time"] = (
    post["delivered_minutes"] <= post["promised_minutes"]
)

print("\n5. ON-TIME DELIVERY")
print(
    post.groupby("is_night")["is_on_time"]
    .mean()
    .mul(100)
    .rename(index={True: "Night", False: "Day"})
)

# 6. Refund rate using original order's night/day classification
refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

refund_links = refunds.merge(
    orders[["order_id", "created_at_ist", "is_night"]],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    validate="many_to_one"
)

refund_links = refund_links[
    refund_links["created_at_ist_y"] >= LAUNCH_DATE
]

post_orders = post.groupby("is_night")["order_id"].nunique()
post_refunds = refund_links.groupby("is_night")["original_order_id"].nunique()

print("\n6. REFUND RATE")
print(
    (post_refunds / post_orders * 100)
    .rename(index={True: "Night", False: "Day"})
)

print("\nKPI ANALYSIS COMPLETED")
