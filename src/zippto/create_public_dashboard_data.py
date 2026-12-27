from pathlib import Path
import json
import shutil
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "processed"
OUTPUT = ROOT / "data" / "dashboard_public"
LAUNCH_DATE = pd.Timestamp("2026-09-28")

OUTPUT.mkdir(parents=True, exist_ok=True)

# 1. Read private source data; never export row-level records.
orders = pd.read_csv(SOURCE / "delivered_orders.csv")
refunds = pd.read_csv(SOURCE / "refunds.csv")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], errors="coerce"
)
orders = orders.dropna(subset=["created_at_ist"]).copy()
orders = orders[orders["created_at_ist"] >= LAUNCH_DATE].copy()

orders["gmv"] = pd.to_numeric(orders["gmv"], errors="coerce").fillna(0)
orders["delivered_minutes"] = pd.to_numeric(
    orders["delivered_minutes"], errors="coerce"
)
orders["promised_minutes"] = pd.to_numeric(
    orders["promised_minutes"], errors="coerce"
)

# 2. Link refunds internally, then discard all order-level identifiers.
refunds["gmv"] = pd.to_numeric(
    refunds["gmv"], errors="coerce"
).fillna(0).abs()

refund_by_order = refunds.groupby("original_order_id")["gmv"].sum()

orders["refunded_gmv"] = (
    orders["order_id"].astype(str)
    .map(refund_by_order)
    .fillna(0)
)
orders["net_gmv"] = orders["gmv"] - orders["refunded_gmv"]

# 3. Derive date and daypart.
orders["hour"] = orders["created_at_ist"].dt.hour
orders["period"] = "Day"
orders.loc[orders["hour"].between(0, 3), "period"] = "Night (00–04)"
orders.loc[orders["hour"].between(22, 23), "period"] = "Late night (22–24)"
orders["order_date"] = orders["created_at_ist"].dt.strftime("%Y-%m-%d")

orders["is_on_time"] = (
    orders["delivered_minutes"].notna()
    & orders["promised_minutes"].notna()
    & (orders["delivered_minutes"] <= orders["promised_minutes"])
)

# 4. Publish only date-city-daypart aggregates.
public_demand = (
    orders.groupby(["order_date", "city", "period"], as_index=False)
    .agg(
        orders=("order_id", "count"),
        gmv_sum=("gmv", "sum"),
        net_gmv_sum=("net_gmv", "sum"),
        on_time_count=("is_on_time", "sum"),
    )
)

# Suppress any unexpectedly small aggregate cell.
if public_demand["orders"].min() < 5:
    raise ValueError("A public aggregate group contains fewer than 5 orders.")

public_demand.to_csv(
    OUTPUT / "daily_city_daypart.csv", index=False
)

# 5. Copy only approved aggregate analysis outputs.
approved_files = {
    "city_hourly_economics.csv": [
        "city_order", "hour_band", "orders", "net_revenue",
        "rider_cost", "store_cost", "total_cm",
        "packaging_cost", "zero_order_store_cost", "cm_per_order",
    ],
    "experiment_summary.csv": [
        "experiment_group", "assigned_users", "night_orders",
        "orders_per_user",
    ],
    "weekly_experiment_lift.csv": [
        "week", "control", "free_delivery",
        "absolute_difference", "relative_lift_pct",
    ],
    "experiment_validation_group_economics_v2.csv": None,
    "experiment_night_margin_summary.csv": None,
}

for filename, columns in approved_files.items():
    frame = pd.read_csv(SOURCE / filename)
    if columns is not None:
        missing = set(columns) - set(frame.columns)
        if missing:
            raise ValueError(f"{filename} missing columns: {sorted(missing)}")
        frame = frame[columns]
    frame.to_csv(OUTPUT / filename, index=False)

# Cleaning summary contains aggregate counts only.
shutil.copy2(
    SOURCE / "cleaning_summary.json",
    OUTPUT / "cleaning_summary.json",
)

# 6. Reconciliation and privacy audit.
source_orders = len(orders)
public_orders = int(public_demand["orders"].sum())

if source_orders != public_orders:
    raise AssertionError("Order counts do not reconcile.")

if abs(
    orders["gmv"].sum() - public_demand["gmv_sum"].sum()
) > 0.01:
    raise AssertionError("GMV does not reconcile.")

if abs(
    orders["net_gmv"].sum() - public_demand["net_gmv_sum"].sum()
) > 0.01:
    raise AssertionError("Net GMV does not reconcile.")

forbidden_columns = {
    "order_id", "original_order_id", "customer_id",
    "store_id", "rider_id", "promo_code",
}

for path in OUTPUT.glob("*.csv"):
    frame = pd.read_csv(path)
    leaked = forbidden_columns.intersection(frame.columns)
    if leaked:
        raise AssertionError(
            f"Sensitive columns found in {path.name}: {sorted(leaked)}"
        )

audit = {
    "analysis_start": str(LAUNCH_DATE.date()),
    "analysis_end": str(orders["created_at_ist"].max().date()),
    "source_delivered_orders": source_orders,
    "public_aggregate_orders": public_orders,
    "public_aggregate_rows": len(public_demand),
    "minimum_orders_per_group": int(public_demand["orders"].min()),
    "cities": sorted(public_demand["city"].unique().tolist()),
    "gmv_reconciles": True,
    "net_gmv_reconciles": True,
    "sensitive_column_check": "passed",
    "grain": "date x city x daypart",
}

(OUTPUT / "public_data_audit.json").write_text(
    json.dumps(audit, indent=2),
    encoding="utf-8",
)

print("PUBLIC DATA PACKAGE CREATED")
print(json.dumps(audit, indent=2))
print("\nFiles:")
for path in sorted(OUTPUT.iterdir()):
    print(f"{path.name}: {path.stat().st_size:,} bytes")
