
import pandas as pd


def calculate_variable_cm(
    orders: pd.DataFrame,
    gross_margin: float,
    packaging_cost: float,
) -> pd.DataFrame:
    """Calculate gross revenue, refund adjustment and variable CM."""

    result = orders.copy()

    result["gross_revenue"] = (
        gross_margin * (result["gmv"] - result["discount"])
        + result["delivery_fee"]
    )

    result["refund_adjustment"] = (
        gross_margin * result["refunded_gmv"]
    )

    result["net_revenue"] = (
        result["gross_revenue"] - result["refund_adjustment"]
    )

    result["variable_cm"] = (
        result["net_revenue"]
        - packaging_cost
        - result["rider_cost_per_order"]
    )

    return result


def allocate_store_cost_per_order(
    store_nights: pd.DataFrame,
) -> pd.DataFrame:
    """Allocate each store-night's fixed cost across its orders.

    Zero-order store-nights retain their full fixed cost in the
    store_nights table but receive zero per-order allocation.
    """

    result = store_nights.copy()

    if (result["order_count"] < 0).any():
        raise ValueError("Order counts cannot be negative.")

    if (result["store_cost"] < 0).any():
        raise ValueError("Store costs cannot be negative.")

    result["store_cost_per_order"] = 0.0

    active = result["order_count"] > 0

    result.loc[active, "store_cost_per_order"] = (
        result.loc[active, "store_cost"]
        / result.loc[active, "order_count"]
    )

    return result
