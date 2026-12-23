
from pathlib import Path
import json
import pandas as pd

# ==========================================================
# ZIPPTO NIGHT OWL - 12 BUSINESS QUESTIONS
# ==========================================================

DATA_DIR = Path("data/processed")
RAW_DIR = Path("data/raw/extracted")
LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00")

# ----------------------------------------------------------
# 1. LOAD DATA
# ----------------------------------------------------------

orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
refunds = pd.read_csv(DATA_DIR / "refunds.csv")
assignments = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
rider_costs = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
raw_orders = pd.read_csv(RAW_DIR / "orders.csv")

with open(RAW_DIR / "cost_sheet.json", "r") as f:
    costs = json.load(f)

# Convert timestamps and numeric fields
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

for col in [
    "gmv", "discount", "delivery_fee",
    "promised_minutes", "delivered_minutes"
]:
    orders[col] = pd.to_numeric(
        orders[col], errors="coerce"
    )

refunds["gmv"] = pd.to_numeric(
    refunds["gmv"], errors="raise"
)

# ----------------------------------------------------------
# 2. PREPARE ALL CLEANED DELIVERED ORDERS
# ----------------------------------------------------------

orders["hour"] = orders["created_at_ist"].dt.hour
orders["is_night"] = orders["hour"].between(0, 3)

orders["order_date"] = (
    orders["created_at_ist"].dt.normalize()
)

# Post-launch delivered orders
post = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

if post.empty:
    raise ValueError("No delivered orders found since launch.")

# ----------------------------------------------------------
# 3. LINK REFUNDS TO ALL ORIGINAL ORDERS
# ----------------------------------------------------------

# Refund order IDs have the -R suffix.
refunds["original_order_id"] = (
    refunds["order_id"].astype(str)
    .str.replace(r"-R$", "", regex=True)
)

# IMPORTANT:
# Use ALL cleaned orders here, not only post-launch orders.
originals = orders[
    [
        "order_id",
        "customer_id",
        "city",
        "created_at_ist",
        "is_night"
    ]
].rename(columns={
    "order_id": "original_order_id",
    "city": "original_city",
    "created_at_ist": "original_created_at_ist",
    "is_night": "original_is_night"
})

refund_links = refunds.merge(
    originals,
    on="original_order_id",
    how="left",
    validate="many_to_one"
)

# Check refund linkage before filtering by launch date.
unlinked_refunds = refund_links[
    refund_links["original_created_at_ist"].isna()
]

if not unlinked_refunds.empty:
    raise ValueError(
        f"{len(unlinked_refunds)} refunds could not be linked "
        "to cleaned delivered orders."
    )

# Retain only refunds belonging to post-launch orders.
post_refunds = refund_links[
    refund_links["original_created_at_ist"] >= LAUNCH_DATE
].copy()

print("\nREFUND LINKAGE VALIDATION")
print("Total refund rows:", len(refunds))
print("Successfully linked refunds:", len(refund_links))
print("Post-launch refund rows:", len(post_refunds))

# ----------------------------------------------------------
# Q1. TOTAL CLEANED DELIVERED ORDERS
# ----------------------------------------------------------

q1 = len(orders)

# ----------------------------------------------------------
# Q2. NET GMV BY CITY SINCE LAUNCH
# Net GMV = Delivered GMV - Refunded GMV
# ----------------------------------------------------------

delivered_gmv = (
    post.groupby("city")["gmv"].sum()
)

refunded_gmv = (
    post_refunds.groupby("original_city")["gmv"]
    .sum()
    .abs()
)

q2 = (
    delivered_gmv.subtract(
        refunded_gmv, fill_value=0
    )
    .sort_values(ascending=False)
)

# ----------------------------------------------------------
# Q3. NIGHT ORDER SHARE
# ----------------------------------------------------------

q3 = (
    post["is_night"].mean() * 100
)

# ----------------------------------------------------------
# Q4. AOV BY NIGHT AND DAY
# AOV = Average GMV per delivered order
# ----------------------------------------------------------

q4 = post.groupby("is_night")["gmv"].mean()

q4.index = q4.index.map({
    True: "Night",
    False: "Day"
})

# ----------------------------------------------------------
# Q5. ON-TIME DELIVERY PERCENTAGE
# ----------------------------------------------------------

post["is_on_time"] = (
    post["delivered_minutes"]
    <= post["promised_minutes"]
)

if post["is_on_time"].isna().any():
    raise ValueError(
        "Missing delivery-time values found in delivered orders."
    )

q5 = (
    post.groupby("is_night")["is_on_time"].mean() * 100
)

q5.index = q5.index.map({
    True: "Night",
    False: "Day"
})

# ----------------------------------------------------------
# Q6. CONTRIBUTION MARGIN PER ORDER
# ----------------------------------------------------------

# Merge rider costs
post = post.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

# Merge store information
post = post.merge(
    stores[
        ["store_id", "city", "night_enabled"]
    ],
    on="store_id",
    how="left",
    suffixes=("_order", "_store"),
    validate="many_to_one"
)

if post["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more orders.")

if post["city_order"].isna().any():
    raise ValueError("Missing order city.")

if post["city_store"].isna().any():
    raise ValueError("Missing store city.")

if (
    post["city_order"] != post["city_store"]
).any():
    raise ValueError("Order city and store city mismatch.")

# Provisional refund accounting assumption:
# Refunds reverse 22% of refunded GMV from goods margin.
gross_margin = costs["gross_margin_on_goods"]

refund_amounts = (
    post_refunds.groupby("original_order_id")["gmv"]
    .sum()
    .abs()
)

post["refunded_gmv"] = (
    post["order_id"]
    .map(refund_amounts)
    .fillna(0)
)

post["net_revenue"] = (
    gross_margin * (post["gmv"] - post["discount"])
    + post["delivery_fee"]
    - gross_margin * post["refunded_gmv"]
)

# Variable contribution margin
post["variable_cm"] = (
    post["net_revenue"]
    - costs["packaging_cost_per_order"]
    - post["rider_cost_per_order"]
)

# ----------------------------------------------------------
# FULL STORE-NIGHT COST GRID
# Include zero-order store-nights.
# ----------------------------------------------------------

night_stores = stores[
    stores["night_enabled"].astype(str).str.lower()
    .isin(["true", "1"])
][["store_id", "city"]].copy()

night_dates = pd.date_range(
    post.loc[post["is_night"], "order_date"].min(),
    post.loc[post["is_night"], "order_date"].max(),
    freq="D"
)

if len(night_dates) == 0:
    raise ValueError("No night-order dates found.")

store_nights = night_stores.assign(
    _key=1
).merge(
    pd.DataFrame({
        "order_date": night_dates,
        "_key": 1
    }),
    on="_key"
).drop(columns="_key")

# Count night orders for each store-night
night_counts = (
    post[post["is_night"]]
    .groupby(["store_id", "order_date"])
    .size()
    .rename("order_count")
    .reset_index()
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left",
    validate="one_to_one"
)

store_nights["order_count"] = (
    store_nights["order_count"]
    .fillna(0)
    .astype(int)
)

store_nights["store_cost"] = (
    costs["night_store_cost_per_store_per_night_inr"]
)

# Allocate cost across active store-nights.
store_nights["store_cost_per_order"] = 0.0

active = store_nights["order_count"] > 0

store_nights.loc[
    active, "store_cost_per_order"
] = (
    store_nights.loc[active, "store_cost"]
    / store_nights.loc[active, "order_count"]
)

# Attach store-night allocation to orders.
post = post.merge(
    store_nights[
        [
            "store_id",
            "order_date",
            "store_cost_per_order"
        ]
    ],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

post["store_cost_per_order"] = (
    post["store_cost_per_order"].fillna(0)
)

# Store cost applies only to night orders.
post.loc[
    ~post["is_night"],
    "store_cost_per_order"
] = 0.0

post["cm"] = (
    post["variable_cm"]
    - post["store_cost_per_order"]
)

# Zero-order store-night costs must still be included.
zero_order_nights = store_nights[
    store_nights["order_count"] == 0
].copy()

zero_order_cost = zero_order_nights["store_cost"].sum()

# Night/day total contribution margin
cm_totals = post.groupby("is_night")["cm"].sum()

cm_counts = post.groupby("is_night")["order_id"].count()

# Include zero-order store-night costs in night CM.
cm_totals.loc[True] -= zero_order_cost

q6 = cm_totals / cm_counts

q6.index = q6.index.map({
    True: "Night",
    False: "Day"
})

# ----------------------------------------------------------
# Q7. CITY WITH MOST NEGATIVE NIGHT CM PER ORDER
# ----------------------------------------------------------

night_city = (
    post[post["is_night"]]
    .groupby("city_order")
    .agg(
        orders=("order_id", "count"),
        total_cm=("cm", "sum")
    )
)

zero_city_cost = (
    zero_order_nights.groupby("city")["store_cost"].sum()
)

night_city["zero_order_store_cost"] = (
    zero_city_cost.reindex(night_city.index).fillna(0)
)

night_city["total_cm"] -= (
    night_city["zero_order_store_cost"]
)

night_city["cm_per_order"] = (
    night_city["total_cm"] / night_city["orders"]
)

if night_city.empty:
    raise ValueError("No night orders available for Q7.")

q7 = night_city["cm_per_order"].idxmin()

# ----------------------------------------------------------
# Q8. NIGHT REPEAT RATE
# ----------------------------------------------------------

night_customer_counts = (
    post[post["is_night"]]
    .groupby("customer_id")["order_id"]
    .count()
)

if len(night_customer_counts) == 0:
    raise ValueError("No night customers available for Q8.")

q8 = (
    (night_customer_counts >= 2).sum()
    / len(night_customer_counts)
    * 100
)

# ----------------------------------------------------------
# Q9. REFUND RATE BY GMV
# Refund classification uses the original order.
# ----------------------------------------------------------

night_refunded_gmv = (
    post_refunds.loc[
        post_refunds["original_is_night"], "gmv"
    ].abs().sum()
)

day_refunded_gmv = (
    post_refunds.loc[
        ~post_refunds["original_is_night"], "gmv"
    ].abs().sum()
)

night_delivered_gmv = (
    post.loc[post["is_night"], "gmv"].sum()
)

day_delivered_gmv = (
    post.loc[~post["is_night"], "gmv"].sum()
)

q9 = {
    "Night": (
        night_refunded_gmv / night_delivered_gmv * 100
        if night_delivered_gmv else 0
    ),
    "Day": (
        day_refunded_gmv / day_delivered_gmv * 100
        if day_delivered_gmv else 0
    )
}

# ----------------------------------------------------------
# Q10. DUPLICATE ORDER ROWS REMOVED
# ----------------------------------------------------------

q10 = int(
    raw_orders["order_id"].duplicated().sum()
)

# ----------------------------------------------------------
# Q11. RAW ROWS WITH UTC TIMESTAMPS
# ----------------------------------------------------------

q11 = int(
    raw_orders["created_at"]
    .astype(str)
    .str.contains(
        r"(Z|[+-]\d{2}:\d{2})$",
        regex=True
    )
    .sum()
)

# ----------------------------------------------------------
# Q12. EXPERIMENT ANALYSIS
# Night orders per assigned user.
# Include users with zero night orders.
# ----------------------------------------------------------

night_order_counts = (
    post[post["is_night"]]
    .groupby("customer_id")["order_id"]
    .count()
)

experiment = assignments[
    ["customer_id", "experiment_group"]
].copy()

if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in experiment assignments.")

experiment = experiment.merge(
    night_order_counts.rename("night_orders"),
    on="customer_id",
    how="left",
    validate="one_to_one"
)

experiment["night_orders"] = (
    experiment["night_orders"].fillna(0)
)

experiment_summary = experiment.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "nunique"),
    night_orders=("night_orders", "sum")
)

experiment_summary["orders_per_user"] = (
    experiment_summary["night_orders"]
    / experiment_summary["assigned_users"]
)

if not {"free_delivery", "control"}.issubset(
    experiment_summary.index
):
    raise ValueError("Expected experiment groups are missing.")

free_rate = experiment_summary.loc[
    "free_delivery", "orders_per_user"
]

control_rate = experiment_summary.loc[
    "control", "orders_per_user"
]

if control_rate == 0:
    raise ValueError(
        "Control order rate is zero; lift cannot be calculated."
    )

q12_lift = (
    (free_rate - control_rate)
    / control_rate
    * 100
)

# ----------------------------------------------------------
# 4. DISPLAY ALL ANSWERS
# ----------------------------------------------------------

print("\n" + "=" * 70)
print("ZIPPTO NIGHT OWL - 12 BUSINESS QUESTIONS")
print("=" * 70)

print(f"\nQ1. Cleaned delivered orders: {q1:,}")

print("\nQ2. Net GMV by city:")
print(q2.round(2))

print(f"\nQ3. Night order share: {q3:.2f}%")

print("\nQ4. Average order value:")
print(q4.round(2))

print("\nQ5. On-time delivery percentage:")
print(q5.round(2))

print("\nQ6. Contribution margin per order:")
print(q6.round(2))

print("\nQ7. City with most negative night CM/order:")
print(q7)

print("\nNight city CM details:")
print(night_city.round(2))

print(f"\nQ8. Night repeat rate: {q8:.2f}%")

print("\nQ9. Refund rate by GMV:")
for group, value in q9.items():
    print(f"{group}: {value:.2f}%")

print(f"\nQ10. Duplicate rows removed: {q10:,}")

print(f"\nQ11. Raw UTC timestamp rows: {q11:,}")

print("\nQ12. Experiment results:")
print(experiment_summary.round(4))

print(f"\nFree-delivery lift: {q12_lift:.2f}%")

# ----------------------------------------------------------
# 5. VALIDATION SUMMARY
# ----------------------------------------------------------

print("\n" + "=" * 70)
print("VALIDATION SUMMARY")
print("=" * 70)

print("All cleaned delivered orders:", len(orders))
print("Post-launch delivered orders:", len(post))
print("Post-launch refund rows:", len(post_refunds))
print("Expected store-nights:", len(store_nights))
print(
    "Zero-order store-nights:",
    len(zero_order_nights)
)
print(
    "Zero-order store cost:",
    round(zero_order_cost, 2)
)
print(
    "Total night store cost:",
    round(store_nights["store_cost"].sum(), 2)
)
print(
    "Experiment assigned users:",
    experiment["customer_id"].nunique()
)

# ----------------------------------------------------------
# 6. EXPORT RESULTS
# ----------------------------------------------------------

answers = [
    {
        "question": 1,
        "metric": "Cleaned delivered orders",
        "answer": int(q1)
    },
    {
        "question": 2,
        "metric": "Net GMV by city",
        "answer": q2.to_dict()
    },
    {
        "question": 3,
        "metric": "Night order share (%)",
        "answer": float(q3)
    },
    {
        "question": 4,
        "metric": "AOV by night/day",
        "answer": q4.to_dict()
    },
    {
        "question": 5,
        "metric": "On-time delivery (%)",
        "answer": q5.to_dict()
    },
    {
        "question": 6,
        "metric": "Contribution margin per order",
        "answer": q6.to_dict()
    },
    {
        "question": 7,
        "metric": "Worst night CM city",
        "answer": q7
    },
    {
        "question": 8,
        "metric": "Night repeat rate (%)",
        "answer": float(q8)
    },
    {
        "question": 9,
        "metric": "Refund rate by GMV (%)",
        "answer": q9
    },
    {
        "question": 10,
        "metric": "Duplicate rows removed",
        "answer": int(q10)
    },
    {
        "question": 11,
        "metric": "Raw UTC timestamp rows",
        "answer": int(q11)
    },
    {
        "question": 12,
        "metric": "Experiment",
        "answer": {
            "groups": experiment_summary.to_dict(),
            "lift_percent": float(q12_lift)
        }
    }
]

with open(DATA_DIR / "final_answers.json", "w") as f:
    json.dump(answers, f, indent=4, default=str)

night_city.to_csv(
    DATA_DIR / "night_city_cm.csv"
)

experiment_summary.to_csv(
    DATA_DIR / "experiment_summary.csv"
)

store_nights.to_csv(
    DATA_DIR / "store_night_cost_audit.csv",
    index=False
)

print("\n" + "=" * 70)
print("OUTPUT FILES SAVED")
print("=" * 70)

print("data/processed/final_answers.json")
print("data/processed/night_city_cm.csv")
print("data/processed/experiment_summary.csv")
print("data/processed/store_night_cost_audit.csv")

print("\nANALYSIS COMPLETED SUCCESSFULLY")
