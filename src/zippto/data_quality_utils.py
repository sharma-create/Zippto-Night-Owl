
from __future__ import annotations

import pandas as pd


VALID_CITIES = {
    "Bengaluru",
    "Mumbai",
    "Gurugram",
    "Hyderabad",
}

VALID_EXPERIMENT_GROUPS = {
    "control",
    "free_delivery",
}


def validate_delivered_orders(orders: pd.DataFrame) -> None:
    """Validate the cleaned delivered-orders dataset."""

    required = {
        "order_id",
        "status",
        "city",
        "created_at_ist",
    }

    missing = required.difference(orders.columns)

    if missing:
        raise ValueError(
            f"Delivered orders missing columns: {sorted(missing)}"
        )

    if orders["order_id"].isna().any():
        raise ValueError("Missing delivered order IDs.")

    if orders["order_id"].duplicated().any():
        raise ValueError("Duplicate delivered order IDs found.")

    if not orders["status"].eq("DELIVERED").all():
        raise ValueError("Non-delivered status found.")

    if orders["city"].isna().any():
        raise ValueError("Missing city values in delivered orders.")

    invalid_cities = set(orders["city"].unique()) - VALID_CITIES

    if invalid_cities:
        raise ValueError(
            f"Invalid city values: {sorted(invalid_cities)}"
        )

    timestamps = pd.to_datetime(
        orders["created_at_ist"],
        errors="coerce"
    )

    if timestamps.isna().any():
        raise ValueError("Missing or invalid IST timestamps.")


def validate_refund_links(
    refunds: pd.DataFrame,
    delivered_orders: pd.DataFrame,
) -> None:
    """Ensure every refund links to exactly one delivered order."""

    required = {"original_order_id"}

    missing = required.difference(refunds.columns)

    if missing:
        raise ValueError(
            f"Refunds missing columns: {sorted(missing)}"
        )

    if refunds["original_order_id"].isna().any():
        raise ValueError("Missing original order IDs in refunds.")

    if refunds["original_order_id"].duplicated().any():
        raise ValueError("Duplicate refund links found.")

    delivered_ids = set(delivered_orders["order_id"])

    unmatched = (
        set(refunds["original_order_id"]) - delivered_ids
    )

    if unmatched:
        raise ValueError(
            f"Unmatched refund links found: {len(unmatched)}"
        )


def validate_experiment_assignments(
    assignments: pd.DataFrame,
    expected_users: int = 42_000,
) -> None:
    """Validate experiment assignment integrity."""

    required = {
        "customer_id",
        "experiment_group",
        "assigned_at",
    }

    missing = required.difference(assignments.columns)

    if missing:
        raise ValueError(
            f"Assignments missing columns: {sorted(missing)}"
        )

    if assignments["customer_id"].isna().any():
        raise ValueError("Missing assigned customer IDs.")

    if assignments["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer assignments found.")

    if len(assignments) != expected_users:
        raise ValueError(
            f"Expected {expected_users} assignments, "
            f"found {len(assignments)}."
        )

    if assignments["experiment_group"].isna().any():
        raise ValueError("Missing experiment group.")

    invalid_groups = (
        set(assignments["experiment_group"].unique())
        - VALID_EXPERIMENT_GROUPS
    )

    if invalid_groups:
        raise ValueError(
            f"Invalid experiment groups: {sorted(invalid_groups)}"
        )

    assigned_dates = pd.to_datetime(
        assignments["assigned_at"],
        errors="coerce"
    )

    if assigned_dates.isna().any():
        raise ValueError("Invalid experiment assignment dates.")


def validate_customer_dimension(
    customers: pd.DataFrame,
) -> None:
    """Validate the cleaned customer dimension table."""

    required = {"customer_id", "city"}

    missing = required - set(customers.columns)

    if missing:
        raise ValueError(
            f"Customers missing columns: {sorted(missing)}"
        )

    if customers["customer_id"].isna().any():
        raise ValueError("Customer IDs cannot be missing.")

    if customers["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs found.")

    if customers["city"].isna().any():
        raise ValueError("Customer cities cannot be missing.")

    invalid = set(customers["city"].unique()) - VALID_CITIES

    if invalid:
        raise ValueError(
            f"Invalid customer cities: {sorted(invalid)}"
        )


def validate_store_dimension(
    stores: pd.DataFrame,
) -> None:
    """Validate the cleaned store dimension table."""

    required = {
        "store_id",
        "city",
        "night_enabled",
    }

    missing = required - set(stores.columns)

    if missing:
        raise ValueError(
            f"Stores missing columns: {sorted(missing)}"
        )

    if stores["store_id"].isna().any():
        raise ValueError("Store IDs cannot be missing.")

    if stores["store_id"].duplicated().any():
        raise ValueError("Duplicate store IDs found.")

    if stores["city"].isna().any():
        raise ValueError("Store cities cannot be missing.")

    invalid = set(stores["city"].unique()) - VALID_CITIES

    if invalid:
        raise ValueError(
            f"Invalid store cities: {sorted(invalid)}"
        )

    if stores["night_enabled"].isna().any():
        raise ValueError("night_enabled cannot contain missing values.")

    if not stores["night_enabled"].map(
        lambda value: isinstance(value, bool)
    ).all():
        raise ValueError(
            "night_enabled must contain only boolean True or False."
        )
