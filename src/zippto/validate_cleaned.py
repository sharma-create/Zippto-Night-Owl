
from pathlib import Path

import pandas as pd

from src.zippto.data_quality_utils import (
    validate_delivered_orders,
    validate_refund_links,
    validate_experiment_assignments,
    validate_customer_dimension,
    validate_store_dimension,
)

DATA_DIR = Path("data/processed")


def main():
    print("=" * 60)
    print("ZIPPTO CLEANED DATA VALIDATION")
    print("=" * 60)

    # Load cleaned datasets
    orders = pd.read_csv(DATA_DIR / "delivered_orders.csv")
    refunds = pd.read_csv(DATA_DIR / "refunds.csv")
    customers = pd.read_csv(DATA_DIR / "customers.csv")
    stores = pd.read_csv(DATA_DIR / "stores.csv")
    assignments = pd.read_csv(
        DATA_DIR / "experiment_assignment.csv"
    )

    # 1. Delivered orders
    print("\n1. DELIVERED ORDER VALIDATION")

    validate_delivered_orders(orders)

    print("PASS: Delivered orders are valid.")
    print("Delivered orders:", len(orders))
    print("Duplicate order IDs:", orders["order_id"].duplicated().sum())
    print("\nCity distribution:")
    print(orders["city"].value_counts(dropna=False))

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"],
        errors="coerce"
    )

    print("\nOrder date range:")
    print("Minimum:", orders["created_at_ist"].min())
    print("Maximum:", orders["created_at_ist"].max())
    print("Missing timestamps:", orders["created_at_ist"].isna().sum())

    # 2. Refund links
    print("\n2. REFUND LINK VALIDATION")

    refunds["original_order_id"] = (
        refunds["order_id"]
        .astype(str)
        .str.replace(r"-R$", "", regex=True)
    )

    validate_refund_links(refunds, orders)

    print("PASS: All refund links are valid and unique.")
    print("Refunds linked to delivered orders:", len(refunds))
    print("Total refunds:", len(refunds))

    # 3. Experiment assignments
    print("\n3. EXPERIMENT ASSIGNMENT VALIDATION")

    validate_experiment_assignments(assignments)

    print("PASS: Experiment assignments are valid.")
    print("\nExperiment groups:")
    print(assignments["experiment_group"].value_counts(dropna=False))

    # 4. Customer dimension
    print("\n4. CUSTOMER DIMENSION VALIDATION")

    validate_customer_dimension(customers)

    print("PASS: Customer dimension is valid.")
    print("Customers:", len(customers))
    print("Customer city distribution:")
    print(customers["city"].value_counts(dropna=False))

    # 5. Store dimension
    print("\n5. STORE DIMENSION VALIDATION")

    validate_store_dimension(stores)

    print("PASS: Store dimension is valid.")
    print("Stores:", len(stores))
    print("Night-enabled stores:")
    print(stores["night_enabled"].value_counts(dropna=False))
    print("Store city distribution:")
    print(stores["city"].value_counts(dropna=False))

    # Final summary
    print("\n" + "=" * 60)
    print("ALL FIVE DATA VALIDATION LAYERS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
