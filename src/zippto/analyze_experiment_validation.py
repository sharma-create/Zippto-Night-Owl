"""Validate and analyze the Zippto free-delivery experiment.

Run from the repository root with:
    python -m src.zippto.analyze_experiment_validation

This script only writes new, explicitly named outputs. It never overwrites an
existing output file and does not modify the source datasets or other analyses.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw" / "extracted"
LAUNCH = pd.Timestamp("2026-09-28")
EXPECTED_ASSIGNED_USERS = 42_000
WEEK_COUNT = 8
GROUPS = ("control", "free_delivery")
TREATMENT = "free_delivery"
CONTROL = "control"

OUTPUTS = {
    "checks": "experiment_validation_checks.csv",
    "preperiod_balance": "experiment_preperiod_balance.csv",
    "city_balance": "experiment_preperiod_city_balance.csv",
    "fee_check": "experiment_delivery_fee_manipulation.csv",
    "customer_outcomes": "experiment_validation_customer_outcomes.csv",
    "group_economics": "experiment_validation_group_economics.csv",
    "comparisons": "experiment_validation_outcome_comparisons.csv",
    "weekly_panel": "experiment_validation_customer_week_panel.csv",
    "weekly_effects": "experiment_validation_weekly_interactions.csv",
    "shared_costs": "experiment_validation_shared_store_costs.csv",
    "weekly_model": "experiment_validation_weekly_model.txt",
}


def require_columns(frame: pd.DataFrame, columns: set[str], label: str) -> None:
    """Fail early with a useful message when a source schema is incomplete."""
    missing = columns.difference(frame.columns)
    if missing:
        raise ValueError(f"{label} is missing required columns: {sorted(missing)}")


def standardized_mean_difference(treated: pd.Series, control: pd.Series) -> float:
    """Return treated-minus-control mean difference divided by pooled SD."""
    treated = pd.to_numeric(treated, errors="coerce").dropna()
    control = pd.to_numeric(control, errors="coerce").dropna()
    if len(treated) < 2 or len(control) < 2:
        return np.nan
    pooled_variance = (
        (len(treated) - 1) * treated.var(ddof=1)
        + (len(control) - 1) * control.var(ddof=1)
    ) / (len(treated) + len(control) - 2)
    if pooled_variance <= 0:
        return 0.0 if treated.mean() == control.mean() else np.nan
    return float((treated.mean() - control.mean()) / np.sqrt(pooled_variance))


def welch_comparison(
    treated: pd.Series, control: pd.Series
) -> dict[str, float | int]:
    """Welch comparison and t-based 95% CI for the difference in means."""
    treated = pd.to_numeric(treated, errors="coerce").dropna()
    control = pd.to_numeric(control, errors="coerce").dropna()
    n_treated, n_control = len(treated), len(control)
    if not n_treated or not n_control:
        return {
            "n_treatment": n_treated,
            "n_control": n_control,
            "treatment_mean": np.nan,
            "control_mean": np.nan,
            "difference_treatment_minus_control": np.nan,
            "ci95_low": np.nan,
            "ci95_high": np.nan,
            "p_value": np.nan,
            "smd": np.nan,
        }

    mean_treated, mean_control = treated.mean(), control.mean()
    difference = mean_treated - mean_control
    variance_t = treated.var(ddof=1) / n_treated if n_treated > 1 else np.nan
    variance_c = control.var(ddof=1) / n_control if n_control > 1 else np.nan
    standard_error = np.sqrt(variance_t + variance_c)
    if np.isfinite(standard_error) and standard_error > 0:
        degrees_freedom = (variance_t + variance_c) ** 2 / (
            variance_t**2 / (n_treated - 1)
            + variance_c**2 / (n_control - 1)
        )
        critical_value = stats.t.ppf(0.975, degrees_freedom)
        ci_low = difference - critical_value * standard_error
        ci_high = difference + critical_value * standard_error
        p_value = stats.ttest_ind(treated, control, equal_var=False).pvalue
    else:
        ci_low = ci_high = difference
        p_value = 1.0 if difference == 0 else 0.0

    return {
        "n_treatment": n_treated,
        "n_control": n_control,
        "treatment_mean": float(mean_treated),
        "control_mean": float(mean_control),
        "difference_treatment_minus_control": float(difference),
        "ci95_low": float(ci_low),
        "ci95_high": float(ci_high),
        "p_value": float(p_value),
        "smd": standardized_mean_difference(treated, control),
    }


def append_check(
    checks: list[dict[str, object]], name: str, passed: bool, detail: str
) -> None:
    """Collect validation evidence for both CSV output and console summary."""
    checks.append({"check": name, "passed": bool(passed), "detail": detail})


def choose_output_paths() -> dict[str, Path]:
    """Choose a whole, unused output set so repeated runs preserve prior files."""
    version = 1
    while True:
        suffix = "" if version == 1 else f"_v{version}"
        paths = {
            key: DATA / f"{Path(filename).stem}{suffix}{Path(filename).suffix}"
            for key, filename in OUTPUTS.items()
        }
        if not any(path.exists() for path in paths.values()):
            return paths
        version += 1


def main() -> None:
    # Repeated runs get a versioned set of names rather than overwriting files.
    output_paths = choose_output_paths()

    assignments = pd.read_csv(DATA / "experiment_assignment.csv")
    orders = pd.read_csv(DATA / "delivered_orders.csv")
    refunds = pd.read_csv(DATA / "refunds.csv")
    customers = pd.read_csv(DATA / "customers.csv")
    stores = pd.read_csv(DATA / "stores.csv")
    rider_costs = pd.read_csv(RAW / "cost_rider_by_hour.csv")
    with (RAW / "cost_sheet.json").open(encoding="utf-8") as file:
        cost_sheet = json.load(file)

    require_columns(assignments, {"customer_id", "experiment_group", "assigned_at"}, "Assignments")
    require_columns(
        orders,
        {"created_at_ist", "gmv", "discount", "delivery_fee", "order_id", "customer_id", "store_id", "is_test"},
        "Delivered orders",
    )
    require_columns(refunds, {"gmv", "original_order_id"}, "Refunds")
    require_columns(customers, {"customer_id", "city"}, "Customers")
    require_columns(stores, {"store_id", "night_enabled"}, "Stores")
    require_columns(rider_costs, {"hour", "rider_cost_per_order"}, "Rider costs")

    # Assignment validation: every randomized customer must have one valid row.
    assignments["assigned_at"] = pd.to_datetime(assignments["assigned_at"], errors="coerce")
    assignment_fields_complete = assignments[
        ["customer_id", "experiment_group", "assigned_at"]
    ].notna().all().all()
    assert assignment_fields_complete, "Assignment data contains missing required values."
    assignment_unique = assignments["customer_id"].is_unique
    assert assignment_unique, "Each customer must have exactly one experiment assignment."
    groups_valid = set(assignments["experiment_group"].dropna().unique()) == set(GROUPS)
    assert groups_valid, "Unexpected or missing experiment group(s)."
    assignment_dates_valid = assignments["assigned_at"].eq(LAUNCH).all()
    assert assignment_dates_valid, "All customers must be assigned on 2026-09-28."
    assert len(assignments) == EXPECTED_ASSIGNED_USERS, (
        f"Expected {EXPECTED_ASSIGNED_USERS:,} assignments, found {len(assignments):,}."
    )
    group_sizes = assignments.groupby("experiment_group")["customer_id"].nunique()
    assert group_sizes.reindex(GROUPS, fill_value=0).sum() == EXPECTED_ASSIGNED_USERS

    customer_ids = set(customers["customer_id"].dropna())
    assigned_ids = set(assignments["customer_id"].dropna())
    missing_customer_records = assigned_ids - customer_ids
    assert not missing_customer_records, (
        f"{len(missing_customer_records)} assigned customers lack customer records."
    )
    customer_city = customers[["customer_id", "city"]].drop_duplicates()
    assert customer_city["customer_id"].is_unique, "Customer city must be unique per customer."
    unassigned_customers = customer_ids - assigned_ids
    assert not unassigned_customers, (
        f"{len(unassigned_customers)} customer records do not have experiment assignments."
    )

    checks: list[dict[str, object]] = []
    append_check(checks, "assignment_customer_unique", assignment_unique, f"{len(assignments):,} assignment rows")
    append_check(checks, "assignment_fields_complete", assignment_fields_complete, "Required assignment fields contain no missing values.")
    append_check(checks, "all_expected_customers_assigned", len(assignments) == EXPECTED_ASSIGNED_USERS, f"expected={EXPECTED_ASSIGNED_USERS}; actual={len(assignments)}")
    append_check(checks, "assignment_dates", assignment_dates_valid, "All assignments are dated 2026-09-28.")
    append_check(checks, "assignment_groups", groups_valid, f"control={group_sizes.get(CONTROL, 0):,}; free_delivery={group_sizes.get(TREATMENT, 0):,}")
    append_check(checks, "assigned_customers_have_city", not missing_customer_records, "Customer metadata joined to every assigned user.")
    append_check(checks, "no_customer_missing_assignment", not unassigned_customers, "Every customer record has an experiment assignment.")

    # Parse local timestamps as stored; the source field is already explicitly IST.
    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"], errors="coerce")
    assert orders["created_at_ist"].notna().all(), "Unparseable created_at_ist in delivered orders."
    orders["is_test"] = orders["is_test"].astype(str).str.strip().str.lower().isin({"true", "1", "yes"})
    orders["gmv"] = pd.to_numeric(orders["gmv"], errors="coerce")
    orders["discount"] = pd.to_numeric(orders["discount"], errors="coerce")
    orders["delivery_fee"] = pd.to_numeric(orders["delivery_fee"], errors="coerce")
    assert orders[["gmv", "discount", "delivery_fee"]].notna().all().all(), "Order financial columns contain missing/non-numeric values."
    assert orders["order_id"].is_unique, "Delivered order IDs must be unique."

    # Baseline counts and GMV include all pre-assignment delivered, non-test orders.
    pre_orders = orders.loc[
        (orders["created_at_ist"] < LAUNCH) & ~orders["is_test"]
    ].copy()
    pre_orders = pre_orders.loc[pre_orders["customer_id"].isin(assigned_ids)]
    baseline_activity = pre_orders.groupby("customer_id").agg(
        pre_order_count=("order_id", "count"),
        pre_gmv=("gmv", "sum"),
    )
    baseline = assignments[["customer_id", "experiment_group"]].merge(
        baseline_activity, on="customer_id", how="left", validate="one_to_one"
    )
    baseline[["pre_order_count", "pre_gmv"]] = baseline[["pre_order_count", "pre_gmv"]].fillna(0)

    pre_balance_rows = []
    for metric in ("pre_order_count", "pre_gmv"):
        result = welch_comparison(
            baseline.loc[baseline["experiment_group"] == TREATMENT, metric],
            baseline.loc[baseline["experiment_group"] == CONTROL, metric],
        )
        result["metric"] = metric
        pre_balance_rows.append(result)
    preperiod_balance = pd.DataFrame(pre_balance_rows)

    # City balance is a pre-experiment customer attribute; report category SMDs
    # and one omnibus chi-square test on the group-by-city contingency table.
    baseline_city = baseline.merge(customer_city, on="customer_id", validate="one_to_one")
    city_table = pd.crosstab(baseline_city["city"], baseline_city["experiment_group"]).reindex(columns=GROUPS, fill_value=0)
    if city_table.shape[0] > 1 and (city_table.sum(axis=0) > 0).all():
        city_chi2, city_p, city_dof, _ = stats.chi2_contingency(city_table)
    else:
        city_chi2, city_p, city_dof = np.nan, np.nan, 0
    city_rows = []
    for city in city_table.index:
        city_indicator = (baseline_city["city"] == city).astype(int)
        result = welch_comparison(
            city_indicator.loc[baseline_city["experiment_group"] == TREATMENT],
            city_indicator.loc[baseline_city["experiment_group"] == CONTROL],
        )
        result.update({"city": city, "overall_chi_square": city_chi2, "overall_dof": city_dof, "overall_p_value": city_p})
        city_rows.append(result)
    city_balance = pd.DataFrame(city_rows)
    append_check(checks, "preperiod_rows_valid", pre_orders["order_id"].is_unique, f"{len(pre_orders):,} pre-experiment delivered non-test orders for assigned customers.")
    append_check(checks, "city_balance_test_computed", np.isfinite(city_p), f"chi-square={city_chi2:.4f}; dof={city_dof}; p={city_p:.6g}")

    # Main post-assignment cohort: delivered, non-test orders on/after launch,
    # for randomized customers only. Assignment is joined many-to-one.
    eligible_orders = orders.loc[
        (orders["created_at_ist"] >= LAUNCH)
        & ~orders["is_test"]
        & orders["customer_id"].isin(assigned_ids)
    ].copy()
    eligible_orders = eligible_orders.merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id", how="left", validate="many_to_one",
    )
    eligible_orders["hour"] = eligible_orders["created_at_ist"].dt.hour
    eligible_orders["is_night"] = eligible_orders["hour"].between(0, 3)
    eligible_orders["order_date"] = eligible_orders["created_at_ist"].dt.normalize()

    # Treatment manipulation is measured separately for day/night. Fees are
    # averaged within customer first, so Welch tests do not treat orders as units.
    fee_rows = []
    for period, mask in (("night", eligible_orders["is_night"]), ("day", ~eligible_orders["is_night"])):
        customer_fees = eligible_orders.loc[mask].groupby("customer_id")["delivery_fee"].mean().rename("mean_delivery_fee")
        fee_data = assignments[["customer_id", "experiment_group"]].merge(
            customer_fees, on="customer_id", how="left", validate="one_to_one"
        )
        # Conditional on having an order in that time period; this is descriptive.
        observed_fees = fee_data.dropna(subset=["mean_delivery_fee"])
        result = welch_comparison(
            observed_fees.loc[observed_fees["experiment_group"] == TREATMENT, "mean_delivery_fee"],
            observed_fees.loc[observed_fees["experiment_group"] == CONTROL, "mean_delivery_fee"],
        )
        result.update({"period": period, "estimand": "customer-average delivery fee among customers with an order in period"})
        fee_rows.append(result)
    fee_check = pd.DataFrame(fee_rows)

    # Read costs rather than duplicating their values in the analysis logic.
    gross_margin = float(cost_sheet["gross_margin_on_goods"])
    packaging_cost = float(cost_sheet["packaging_cost_per_order"])
    shared_store_cost_per_night = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    assert 0 < gross_margin < 1 and packaging_cost >= 0 and shared_store_cost_per_night >= 0
    rider_costs["hour"] = pd.to_numeric(rider_costs["hour"], errors="raise").astype(int)
    rider_costs["rider_cost_per_order"] = pd.to_numeric(rider_costs["rider_cost_per_order"], errors="raise")
    assert rider_costs["hour"].is_unique, "Rider costs must have one row per hour."
    assert set(rider_costs["hour"]) == set(range(24)), "Rider costs must cover all 24 hours."
    eligible_orders = eligible_orders.merge(
        rider_costs[["hour", "rider_cost_per_order"]], on="hour", how="left", validate="many_to_one"
    )
    assert eligible_orders["rider_cost_per_order"].notna().all(), "Some eligible orders have no rider cost."

    # Refund assumption (provisional): subtract goods gross-margin dollars on
    # absolute refunded GMV and attach that amount to its eligible original order.
    refunds["gmv"] = pd.to_numeric(refunds["gmv"], errors="coerce")
    assert refunds["gmv"].notna().all(), "Refund GMV contains missing/non-numeric values."
    assert (refunds["gmv"] <= 0).all(), "Refund input is expected to contain negative GMV only."
    eligible_orders["order_id_key"] = eligible_orders["order_id"].astype(str)
    refunds["original_order_id_key"] = refunds["original_order_id"].astype(str)
    eligible_order_ids = set(eligible_orders["order_id_key"])
    linked_refunds = refunds.loc[refunds["original_order_id_key"].isin(eligible_order_ids)].copy()
    linked_refunds["refund_adjustment"] = gross_margin * linked_refunds["gmv"].abs()
    refund_by_order = linked_refunds.groupby("original_order_id_key")["refund_adjustment"].sum()
    eligible_orders["refund_adjustment"] = eligible_orders["order_id_key"].map(refund_by_order).fillna(0)

    # Variable contribution margin: revenue less refund adjustment, rider, and
    # packaging. No shared fixed store-night cost is assigned to either group.
    eligible_orders["net_revenue_before_refund"] = (
        gross_margin * (eligible_orders["gmv"] - eligible_orders["discount"])
        + eligible_orders["delivery_fee"]
    )
    eligible_orders["variable_cm"] = (
        eligible_orders["net_revenue_before_refund"]
        - eligible_orders["refund_adjustment"]
        - eligible_orders["rider_cost_per_order"]
        - packaging_cost
    )
    assert np.isfinite(eligible_orders["variable_cm"]).all(), "Variable contribution margin contains non-finite values."

    # Customer-grain population explicitly includes assigned zero-order users.
    post_customer = eligible_orders.groupby("customer_id").agg(
        delivered_orders=("order_id", "count"),
        night_orders=("is_night", "sum"),
        gmv=("gmv", "sum"),
        net_revenue_before_refund=("net_revenue_before_refund", "sum"),
        refund_adjustment=("refund_adjustment", "sum"),
        variable_cm=("variable_cm", "sum"),
    )
    customer = assignments.merge(
        post_customer, left_on="customer_id", right_index=True, how="left", validate="one_to_one"
    )
    count_columns = ["delivered_orders", "night_orders"]
    value_columns = ["gmv", "net_revenue_before_refund", "refund_adjustment", "variable_cm"]
    customer[count_columns + value_columns] = customer[count_columns + value_columns].fillna(0)
    customer["any_order_conversion"] = (customer["delivered_orders"] > 0).astype(int)
    customer["night_order_conversion"] = (customer["night_orders"] > 0).astype(int)
    customer["orders_per_assigned_user"] = customer["delivered_orders"]
    customer["night_orders_per_assigned_user"] = customer["night_orders"]
    customer["aov_conditional_descriptive"] = np.where(
        customer["delivered_orders"] > 0, customer["gmv"] / customer["delivered_orders"], np.nan
    )
    customer["gmv_per_assigned_user"] = customer["gmv"]
    customer["net_revenue_before_refund_per_assigned_user"] = customer["net_revenue_before_refund"]
    customer["net_revenue_after_provisional_refunds_per_assigned_user"] = (
        customer["net_revenue_before_refund"] - customer["refund_adjustment"]
    )
    customer["variable_cm_per_assigned_user"] = customer["variable_cm"]
    customer["variable_cm_per_order_conditional"] = np.where(
        customer["delivered_orders"] > 0, customer["variable_cm"] / customer["delivered_orders"], np.nan
    )
    assert len(customer) == EXPECTED_ASSIGNED_USERS and customer["customer_id"].is_unique

    outcome_metrics = [
        "any_order_conversion", "night_order_conversion", "orders_per_assigned_user",
        "night_orders_per_assigned_user", "aov_conditional_descriptive",
        "gmv_per_assigned_user", "net_revenue_before_refund_per_assigned_user",
        "net_revenue_after_provisional_refunds_per_assigned_user",
        "variable_cm_per_assigned_user", "variable_cm_per_order_conditional",
    ]
    comparison_rows = []
    group_summary_rows = []
    for metric in outcome_metrics:
        t_values = customer.loc[customer["experiment_group"] == TREATMENT, metric]
        c_values = customer.loc[customer["experiment_group"] == CONTROL, metric]
        compared = welch_comparison(t_values, c_values)
        compared["metric"] = metric
        compared["metric_note"] = (
            "Conditional on purchasers; descriptive" if metric in {"aov_conditional_descriptive", "variable_cm_per_order_conditional"}
            else "Customer-level intention-to-treat population, including zero-order customers"
        )
        comparison_rows.append(compared)
        for group in GROUPS:
            vals = customer.loc[customer["experiment_group"] == group, metric]
            group_summary_rows.append({
                "metric": metric, "experiment_group": group, "assigned_users": len(vals),
                "mean": vals.mean(), "std_dev": vals.std(ddof=1), "non_missing_users": vals.notna().sum(),
                "metric_note": compared["metric_note"],
            })
    comparisons = pd.DataFrame(comparison_rows)
    customer_outcomes = pd.DataFrame(group_summary_rows)
    group_economics = customer.groupby("experiment_group").agg(
        assigned_users=("customer_id", "nunique"),
        customers_with_any_order=("any_order_conversion", "sum"),
        customers_with_night_order=("night_order_conversion", "sum"),
        delivered_orders=("delivered_orders", "sum"),
        night_orders=("night_orders", "sum"),
        total_gmv=("gmv", "sum"),
        net_revenue_before_refund=("net_revenue_before_refund", "sum"),
        provisional_refund_adjustment=("refund_adjustment", "sum"),
        variable_cm=("variable_cm", "sum"),
    ).reset_index()
    group_economics["any_order_conversion"] = (
        group_economics["customers_with_any_order"] / group_economics["assigned_users"]
    )
    group_economics["night_order_conversion"] = (
        group_economics["customers_with_night_order"] / group_economics["assigned_users"]
    )
    group_economics["gmv_per_assigned_user"] = group_economics["total_gmv"] / group_economics["assigned_users"]
    group_economics["net_revenue_before_refund_per_assigned_user"] = (
        group_economics["net_revenue_before_refund"] / group_economics["assigned_users"]
    )
    group_economics["net_revenue_after_provisional_refunds_per_assigned_user"] = (
        (group_economics["net_revenue_before_refund"] - group_economics["provisional_refund_adjustment"])
        / group_economics["assigned_users"]
    )
    group_economics["variable_cm_per_assigned_user"] = (
        group_economics["variable_cm"] / group_economics["assigned_users"]
    )
    group_economics["aggregate_variable_cm_per_order"] = (
        group_economics["variable_cm"] / group_economics["delivered_orders"]
    )

    # Shared costs are presented as a separate exposure, never treated as a
    # treatment-specific independent cost. Count enabled store-nights across
    # calendar dates from launch through the last observed eligible order date.
    stores["night_enabled"] = stores["night_enabled"].astype(str).str.strip().str.lower().isin({"true", "1", "yes"})
    enabled_store_ids = set(stores.loc[stores["night_enabled"], "store_id"])
    max_observed_date = eligible_orders["order_date"].max() if not eligible_orders.empty else LAUNCH
    observed_dates = pd.date_range(LAUNCH, max_observed_date, freq="D")
    shared_store_costs = pd.MultiIndex.from_product(
        [sorted(enabled_store_ids), observed_dates], names=["store_id", "order_date"]
    ).to_frame(index=False)
    shared_store_costs = shared_store_costs.merge(stores[["store_id", "city"]], on="store_id", how="left", validate="many_to_one")
    observed_night_counts = (
        eligible_orders.loc[eligible_orders["is_night"] & eligible_orders["store_id"].isin(enabled_store_ids)]
        .groupby(["store_id", "order_date"]).size().rename("observed_night_orders").reset_index()
    )
    shared_store_costs = shared_store_costs.merge(observed_night_counts, on=["store_id", "order_date"], how="left", validate="one_to_one")
    shared_store_costs["observed_night_orders"] = shared_store_costs["observed_night_orders"].fillna(0).astype(int)
    shared_store_costs["shared_fixed_cost"] = shared_store_cost_per_night
    shared_store_costs["cost_scope_note"] = "Shared store-night fixed cost; not allocated to either experiment group."

    # Eight complete cohort weeks, including customers with zero orders in each.
    # Weeks are seven-day bins from assignment date, with week 1 as reference.
    panel_orders = eligible_orders.copy()
    panel_orders["week"] = ((panel_orders["created_at_ist"].dt.normalize() - LAUNCH).dt.days // 7) + 1
    panel_orders = panel_orders.loc[panel_orders["week"].between(1, WEEK_COUNT)]
    weekly_counts = panel_orders.groupby(["customer_id", "week"]).agg(
        delivered_orders=("order_id", "count"), night_orders=("is_night", "sum")
    ).reset_index()
    panel = pd.MultiIndex.from_product(
        [assignments["customer_id"], range(1, WEEK_COUNT + 1)], names=["customer_id", "week"]
    ).to_frame(index=False)
    panel = panel.merge(assignments[["customer_id", "experiment_group"]], on="customer_id", validate="many_to_one")
    panel = panel.merge(weekly_counts, on=["customer_id", "week"], how="left", validate="one_to_one")
    panel[["delivered_orders", "night_orders"]] = panel[["delivered_orders", "night_orders"]].fillna(0)
    panel["treated"] = (panel["experiment_group"] == TREATMENT).astype(int)
    assert len(panel) == EXPECTED_ASSIGNED_USERS * WEEK_COUNT

    # OLS on customer-week order counts, clustered by randomized customer.
    # The interaction coefficients compare each week's treatment effect to week 1.
    for week in range(2, WEEK_COUNT + 1):
        panel[f"week_{week}"] = (panel["week"] == week).astype(int)
        panel[f"treat_week_{week}"] = panel["treated"] * panel[f"week_{week}"]
    week_columns = [f"week_{week}" for week in range(2, WEEK_COUNT + 1)]
    interaction_columns = [f"treat_week_{week}" for week in range(2, WEEK_COUNT + 1)]
    design = sm.add_constant(panel[["treated"] + week_columns + interaction_columns], has_constant="add")
    weekly_model = sm.OLS(panel["night_orders"], design).fit(
        cov_type="cluster", cov_kwds={"groups": panel["customer_id"]}
    )
    restriction = np.zeros((len(interaction_columns), len(weekly_model.params)))
    parameter_names = list(weekly_model.params.index)
    for row_index, term in enumerate(interaction_columns):
        restriction[row_index, parameter_names.index(term)] = 1
    joint_test = weekly_model.wald_test(restriction, scalar=True)
    weekly_effect_rows = []
    for term in interaction_columns:
        ci = weekly_model.conf_int().loc[term]
        weekly_effect_rows.append({
            "term": term, "week": int(term.rsplit("_", 1)[1]),
            "effect_vs_week1": weekly_model.params[term],
            "ci95_low": ci.iloc[0], "ci95_high": ci.iloc[1],
            "p_value": weekly_model.pvalues[term],
            "standard_error_customer_clustered": weekly_model.bse[term],
        })
    weekly_effects = pd.DataFrame(weekly_effect_rows)
    weekly_effects["joint_interaction_wald_statistic"] = float(np.asarray(joint_test.statistic).squeeze())
    weekly_effects["joint_interaction_p_value"] = float(np.asarray(joint_test.pvalue).squeeze())
    weekly_effects["joint_interaction_df"] = len(interaction_columns)
    weekly_effects["outcome"] = "night_orders per customer-week; week 1 reference"

    # Additional hard checks guard against bad joins, incomplete cost coverage,
    # duplicate rows, and accidental loss of randomized users.
    append_check(checks, "post_orders_are_eligible", bool((eligible_orders["created_at_ist"] >= LAUNCH).all() and (~eligible_orders["is_test"]).all()), f"{len(eligible_orders):,} delivered non-test post-launch orders.")
    append_check(checks, "order_assignment_join_complete", eligible_orders["experiment_group"].notna().all(), "Eligible orders linked to one assignment.")
    append_check(checks, "rider_cost_coverage", eligible_orders["rider_cost_per_order"].notna().all(), "Every hour 0-23 has a rider cost.")
    append_check(checks, "customer_population_complete", len(customer) == EXPECTED_ASSIGNED_USERS, f"{len(customer):,} assigned customers retained, including zero-order users.")
    append_check(checks, "weekly_panel_complete", len(panel) == EXPECTED_ASSIGNED_USERS * WEEK_COUNT, f"{len(panel):,} rows = assigned customers × {WEEK_COUNT} weeks.")
    append_check(checks, "refund_adjustment_assumption", True, f"Provisional: {len(linked_refunds):,} linked refunds; adjustment = {gross_margin:.0%} × absolute refunded GMV.")

    # Write only new outputs after all computations and assertions succeed.
    pd.DataFrame(checks).to_csv(output_paths["checks"], index=False)
    preperiod_balance.to_csv(output_paths["preperiod_balance"], index=False)
    city_balance.to_csv(output_paths["city_balance"], index=False)
    fee_check.to_csv(output_paths["fee_check"], index=False)
    customer_outcomes.to_csv(output_paths["customer_outcomes"], index=False)
    group_economics.to_csv(output_paths["group_economics"], index=False)
    comparisons.to_csv(output_paths["comparisons"], index=False)
    panel.to_csv(output_paths["weekly_panel"], index=False)
    weekly_effects.to_csv(output_paths["weekly_effects"], index=False)
    shared_store_costs.to_csv(output_paths["shared_costs"], index=False)
    output_paths["weekly_model"].write_text(weekly_model.summary().as_text(), encoding="utf-8")

    # Readable top-line report includes the inference unit and key caveats.
    print("\nEXPERIMENT VALIDATION")
    print(f"Assigned users: control={group_sizes.get(CONTROL, 0):,}; free_delivery={group_sizes.get(TREATMENT, 0):,}")
    print(f"Eligible post-assignment delivered non-test orders: {len(eligible_orders):,}")
    print("\nPRE-EXPERIMENT CUSTOMER BALANCE (Welch; treatment minus control)")
    print(preperiod_balance[["metric", "treatment_mean", "control_mean", "difference_treatment_minus_control", "ci95_low", "ci95_high", "p_value", "smd"]].round(4).to_string(index=False))
    print(f"Pre-period city balance: chi-square={city_chi2:.3f}, df={city_dof}, p={city_p:.4g}")
    print("\nCUSTOMER-LEVEL TREATMENT MINUS CONTROL (Welch; 95% CI)")
    print(comparisons[["metric", "treatment_mean", "control_mean", "difference_treatment_minus_control", "ci95_low", "ci95_high", "p_value"]].round(4).to_string(index=False))
    print("\nGROUP ECONOMICS (aggregate variable CM per delivered order is order-weighted)")
    print(group_economics[["experiment_group", "assigned_users", "delivered_orders", "night_orders", "gmv_per_assigned_user", "net_revenue_before_refund_per_assigned_user", "net_revenue_after_provisional_refunds_per_assigned_user", "variable_cm_per_assigned_user", "aggregate_variable_cm_per_order"]].round(4).to_string(index=False))
    print("\nDELIVERY-FEE MANIPULATION CHECK (customer averages, conditional on ordering)")
    print(fee_check[["period", "treatment_mean", "control_mean", "difference_treatment_minus_control", "ci95_low", "ci95_high", "p_value"]].round(4).to_string(index=False))
    print("\nWEEKLY TREATMENT-BY-WEEK JOINT TEST")
    print(f"Wald statistic={float(np.asarray(joint_test.statistic).squeeze()):.4f}; df={len(interaction_columns)}; p={float(np.asarray(joint_test.pvalue).squeeze()):.4g}")
    print("\nSHARED STORE-NIGHT COST (not allocated to either arm)")
    print(f"Enabled store-nights: {len(shared_store_costs):,}; shared cost total: ₹{shared_store_costs['shared_fixed_cost'].sum():,.2f}; through {max_observed_date.date()}")
    print("\nVALIDATION CHECKS")
    for check in checks:
        print(f"{'PASS' if check['passed'] else 'FAIL'} - {check['check']}: {check['detail']}")
    print("\nAssumptions/limitations: Welch tests use customer as the experimental unit; AOV and fee checks are conditional/descriptive among purchasers. Refunds use the provisional gross-margin adjustment. Weekly effects are relative to week 1 with customer-clustered standard errors. Shared fixed store costs are reported separately, not allocated to treatment arms.")
    print("\nSAVED OUTPUTS")
    for path in output_paths.values():
        print(path)


if __name__ == "__main__":
    main()
