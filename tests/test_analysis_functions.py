
import numpy as np
import pandas as pd
import pytest
from src.zippto.data_quality_utils import (
    validate_delivered_orders,
    validate_refund_links,
    validate_experiment_assignments,
)
from src.zippto.analyze_experiment_validation import (
    require_columns,
    standardized_mean_difference,
    welch_comparison,
)
from src.zippto.economics_utils import (
    calculate_variable_cm,
    allocate_store_cost_per_order,
)
from src.zippto.data_quality_utils import (
    validate_customer_dimension,
    validate_store_dimension,
)

# --------------------------------------------------
# Hour-band classification
# Mirrors the documented production hour-band rules.
# --------------------------------------------------

@pytest.mark.parametrize(
    "hour, expected",
    [
        (0, "00-04 Night"),
        (3, "00-04 Night"),
        (4, "04-06 Early Morning"),
        (5, "04-06 Early Morning"),
        (6, "06-22 Day"),
        (21, "06-22 Day"),
        (22, "22-24 Late Night"),
        (23, "22-24 Late Night"),
    ],
)
def test_hour_band_boundaries(hour, expected):
    if 0 <= hour < 4:
        actual = "00-04 Night"
    elif 4 <= hour < 6:
        actual = "04-06 Early Morning"
    elif 6 <= hour < 22:
        actual = "06-22 Day"
    else:
        actual = "22-24 Late Night"

    assert actual == expected


# --------------------------------------------------
# Required-column validation
# --------------------------------------------------

def test_require_columns_passes_when_columns_exist():
    frame = pd.DataFrame({
        "customer_id": ["C001"],
        "experiment_group": ["control"],
    })

    require_columns(
        frame,
        {"customer_id", "experiment_group"},
        "assignments",
    )


def test_require_columns_raises_for_missing_columns():
    frame = pd.DataFrame({"customer_id": ["C001"]})

    with pytest.raises(ValueError, match="missing required columns"):
        require_columns(
            frame,
            {"customer_id", "experiment_group"},
            "assignments",
        )


# --------------------------------------------------
# Standardized mean difference
# --------------------------------------------------

def test_standardized_mean_difference_equal_groups():
    treated = pd.Series([10, 20, 30])
    control = pd.Series([10, 20, 30])

    result = standardized_mean_difference(treated, control)

    assert result == pytest.approx(0.0)


def test_standardized_mean_difference_direction():
    treated = pd.Series([20, 21, 22, 23])
    control = pd.Series([10, 11, 12, 13])

    result = standardized_mean_difference(treated, control)

    assert result > 0


def test_standardized_mean_difference_handles_insufficient_data():
    treated = pd.Series([10])
    control = pd.Series([10, 20])

    result = standardized_mean_difference(treated, control)

    assert np.isnan(result)


# --------------------------------------------------
# Welch comparison
# --------------------------------------------------

def test_welch_comparison_returns_expected_difference():
    treated = pd.Series([12, 13, 14, 15, 16])
    control = pd.Series([10, 11, 12, 13, 14])

    result = welch_comparison(treated, control)

    assert result["difference_treatment_minus_control"] == pytest.approx(2.0)
    assert result["n_treatment"] == 5
    assert result["n_control"] == 5
    assert result["ci95_low"] < result["difference_treatment_minus_control"]
    assert result["ci95_high"] > result["difference_treatment_minus_control"]


def test_welch_comparison_handles_empty_group():
    treated = pd.Series([], dtype=float)
    control = pd.Series([10, 20, 30])

    result = welch_comparison(treated, control)

    assert result["n_treatment"] == 0
    assert result["n_control"] == 3
    assert np.isnan(result["p_value"])

# --------------------------------------------------
# Unit economics
# --------------------------------------------------

def test_calculate_variable_cm():
    orders = pd.DataFrame({
        "gmv": [1000.0],
        "discount": [100.0],
        "delivery_fee": [25.0],
        "refunded_gmv": [200.0],
        "rider_cost_per_order": [40.0],
    })

    result = calculate_variable_cm(
        orders,
        gross_margin=0.22,
        packaging_cost=7.0,
    )

    assert result.loc[0, "gross_revenue"] == pytest.approx(223.0)
    assert result.loc[0, "refund_adjustment"] == pytest.approx(44.0)
    assert result.loc[0, "net_revenue"] == pytest.approx(179.0)
    assert result.loc[0, "variable_cm"] == pytest.approx(132.0)


def test_calculate_variable_cm_without_refunds():
    orders = pd.DataFrame({
        "gmv": [500.0],
        "discount": [0.0],
        "delivery_fee": [15.0],
        "refunded_gmv": [0.0],
        "rider_cost_per_order": [34.0],
    })

    result = calculate_variable_cm(orders, 0.22, 7.0)

    assert result.loc[0, "variable_cm"] == pytest.approx(84.0)


def test_store_cost_allocation():
    store_nights = pd.DataFrame({
        "order_count": [10, 20],
        "store_cost": [2300.0, 2300.0],
    })

    result = allocate_store_cost_per_order(store_nights)

    assert result["store_cost_per_order"].tolist() == pytest.approx(
        [230.0, 115.0]
    )


def test_zero_order_store_night():
    store_nights = pd.DataFrame({
        "order_count": [0],
        "store_cost": [2300.0],
    })

    result = allocate_store_cost_per_order(store_nights)

    assert result.loc[0, "store_cost_per_order"] == 0.0
    assert result.loc[0, "store_cost"] == 2300.0


def test_negative_order_count_is_rejected():
    store_nights = pd.DataFrame({
        "order_count": [-1],
        "store_cost": [2300.0],
    })

    with pytest.raises(ValueError, match="Order counts"):
        allocate_store_cost_per_order(store_nights)


def test_negative_store_cost_is_rejected():
    store_nights = pd.DataFrame({
        "order_count": [10],
        "store_cost": [-2300.0],
    })

    with pytest.raises(ValueError, match="Store costs"):
        allocate_store_cost_per_order(store_nights)

# --------------------------------------------------
# Data quality validation
# --------------------------------------------------

def valid_orders():
    return pd.DataFrame({
        "order_id": ["O001", "O002"],
        "status": ["DELIVERED", "DELIVERED"],
        "city": ["Hyderabad", "Mumbai"],
        "created_at_ist": [
            "2026-10-01 01:30:00",
            "2026-10-01 14:30:00",
        ],
    })


def test_valid_delivered_orders():
    validate_delivered_orders(valid_orders())


def test_duplicate_order_ids_are_rejected():
    orders = valid_orders()
    orders.loc[1, "order_id"] = "O001"

    with pytest.raises(ValueError, match="Duplicate"):
        validate_delivered_orders(orders)


def test_non_delivered_status_is_rejected():
    orders = valid_orders()
    orders.loc[1, "status"] = "CANCELLED"

    with pytest.raises(ValueError, match="Non-delivered"):
        validate_delivered_orders(orders)


def test_invalid_city_is_rejected():
    orders = valid_orders()
    orders.loc[1, "city"] = "Unknown City"

    with pytest.raises(ValueError, match="Invalid city"):
        validate_delivered_orders(orders)


def test_missing_timestamp_is_rejected():
    orders = valid_orders()
    orders.loc[0, "created_at_ist"] = None

    with pytest.raises(ValueError, match="timestamps"):
        validate_delivered_orders(orders)


def test_valid_refund_links():
    refunds = pd.DataFrame({
        "original_order_id": ["O001"]
    })

    validate_refund_links(refunds, valid_orders())


def test_unmatched_refund_is_rejected():
    refunds = pd.DataFrame({
        "original_order_id": ["O999"]
    })

    with pytest.raises(ValueError, match="Unmatched"):
        validate_refund_links(refunds, valid_orders())


def test_duplicate_refund_links_are_rejected():
    refunds = pd.DataFrame({
        "original_order_id": ["O001", "O001"]
    })

    with pytest.raises(ValueError, match="Duplicate"):
        validate_refund_links(refunds, valid_orders())


def valid_assignments():
    return pd.DataFrame({
        "customer_id": ["C001", "C002"],
        "experiment_group": ["control", "free_delivery"],
        "assigned_at": ["2026-09-28", "2026-09-28"],
    })


def test_valid_experiment_assignments():
    validate_experiment_assignments(
        valid_assignments(),
        expected_users=2,
    )


def test_duplicate_customer_assignment_is_rejected():
    assignments = valid_assignments()
    assignments.loc[1, "customer_id"] = "C001"

    with pytest.raises(ValueError, match="Duplicate"):
        validate_experiment_assignments(assignments, 2)


def test_invalid_experiment_group_is_rejected():
    assignments = valid_assignments()
    assignments.loc[1, "experiment_group"] = "unknown"

    with pytest.raises(ValueError, match="Invalid experiment groups"):
        validate_experiment_assignments(assignments, 2)


def test_wrong_assignment_count_is_rejected():
    with pytest.raises(ValueError, match="Expected 3 assignments"):
        validate_experiment_assignments(valid_assignments(), 3)


def test_valid_customer_dimension():
    customers = pd.DataFrame({
        "customer_id": ["C1", "C2", "C3"],
        "city": ["Bengaluru", "Mumbai", "Hyderabad"],
    })

    validate_customer_dimension(customers)


def test_duplicate_customer_dimension_id():
    customers = pd.DataFrame({
        "customer_id": ["C1", "C1"],
        "city": ["Bengaluru", "Mumbai"],
    })

    with pytest.raises(ValueError, match="Duplicate customer IDs"):
        validate_customer_dimension(customers)


def test_invalid_customer_dimension_city():
    customers = pd.DataFrame({
        "customer_id": ["C1"],
        "city": ["Chennai"],
    })

    with pytest.raises(ValueError, match="Invalid customer cities"):
        validate_customer_dimension(customers)


def test_valid_store_dimension():
    stores = pd.DataFrame({
        "store_id": ["S1", "S2"],
        "city": ["Bengaluru", "Mumbai"],
        "night_enabled": [True, False],
    })

    validate_store_dimension(stores)


def test_duplicate_store_dimension_id():
    stores = pd.DataFrame({
        "store_id": ["S1", "S1"],
        "city": ["Bengaluru", "Mumbai"],
        "night_enabled": [True, False],
    })

    with pytest.raises(ValueError, match="Duplicate store IDs"):
        validate_store_dimension(stores)


def test_invalid_store_dimension_city():
    stores = pd.DataFrame({
        "store_id": ["S1"],
        "city": ["Chennai"],
        "night_enabled": [True],
    })

    with pytest.raises(ValueError, match="Invalid store cities"):
        validate_store_dimension(stores)


def test_missing_store_night_enabled():
    stores = pd.DataFrame({
        "store_id": ["S1"],
        "city": ["Bengaluru"],
        "night_enabled": [None],
    })

    with pytest.raises(ValueError, match="night_enabled"):
        validate_store_dimension(stores)


def test_integer_store_night_enabled_rejected():
    stores = pd.DataFrame({
        "store_id": ["S1", "S2"],
        "city": ["Bengaluru", "Mumbai"],
        "night_enabled": [1, 0],
    })

    with pytest.raises(ValueError, match="boolean True or False"):
        validate_store_dimension(stores)
