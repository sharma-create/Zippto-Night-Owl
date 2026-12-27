from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "dashboard_public"

NIGHT = "Night (00–04)"
DAY = "Day (04–22)"
LATE = "Late night (22–24)"
DAYPART_ORDER = [NIGHT, DAY, LATE]

st.set_page_config(
    page_title="Zippto Night Owl | Public Competition Demo",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
      [data-testid="stMetric"] {
        background: rgba(120, 120, 120, 0.08);
        border: 1px solid rgba(120, 120, 120, 0.16);
        padding: 14px 16px;
        border-radius: 12px;
      }
      .public-banner {
        padding: 0.7rem 1rem;
        border: 1px solid rgba(70, 140, 110, .45);
        border-radius: 10px;
        margin-bottom: 1rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def require_columns(frame: pd.DataFrame, columns: set[str], filename: str) -> None:
    missing = sorted(columns - set(frame.columns))
    if missing:
        raise ValueError(f"{filename} is missing columns: {', '.join(missing)}")


@st.cache_data(show_spinner="Loading aggregated public Zippto data...")
def load_data() -> dict:
    required = {
        "orders": "daily_city_daypart.csv",
        "city_hourly": "city_hourly_economics.csv",
        "experiment": "experiment_summary.csv",
        "weekly_experiment": "weekly_experiment_lift.csv",
        "experiment_group_economics": "experiment_validation_group_economics_v2.csv",
        "cleaning_summary": "cleaning_summary.json",
        "audit": "public_data_audit.json",
    }
    missing = [name for name in required.values() if not (DATA / name).is_file()]
    if missing:
        raise FileNotFoundError(
            "Missing public data files: " + ", ".join(missing)
            + ". Run `python -m src.zippto.create_public_dashboard_data` first."
        )

    data = {}
    for key, filename in required.items():
        path = DATA / filename
        if filename.endswith(".json"):
            data[key] = json.loads(path.read_text(encoding="utf-8"))
        else:
            data[key] = pd.read_csv(path)

    orders = data["orders"].copy()
    require_columns(
        orders,
        {"order_date", "city", "period", "orders", "gmv_sum", "net_gmv_sum", "on_time_count"},
        "daily_city_daypart.csv",
    )
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce").dt.date
    for col in ["orders", "gmv_sum", "net_gmv_sum", "on_time_count"]:
        orders[col] = pd.to_numeric(orders[col], errors="coerce").fillna(0)

    # The public generator writes "Day"; give it an explicit dashboard label.
    orders["period"] = orders["period"].replace({"Day": DAY})
    orders["period"] = pd.Categorical(orders["period"], DAYPART_ORDER, ordered=True)

    require_columns(
        data["city_hourly"],
        {"city_order", "hour_band", "orders", "net_revenue", "rider_cost",
         "store_cost", "packaging_cost", "total_cm", "cm_per_order"},
        "city_hourly_economics.csv",
    )
    require_columns(
        data["experiment"],
        {"experiment_group", "assigned_users", "night_orders", "orders_per_user"},
        "experiment_summary.csv",
    )
    require_columns(
        data["weekly_experiment"],
        {"week", "control", "free_delivery"},
        "weekly_experiment_lift.csv",
    )
    require_columns(
        data["experiment_group_economics"],
        {"experiment_group", "assigned_users", "customers_with_any_order",
         "customers_with_night_order", "delivered_orders", "night_orders",
         "any_order_conversion", "night_order_conversion", "gmv_per_assigned_user",
         "variable_cm_per_assigned_user", "aggregate_variable_cm_per_order"},
        "experiment_validation_group_economics_v2.csv",
    )

    # Optional aggregate statistical output. No individual-level rows are accepted.
    outcome_path = DATA / "experiment_validation_outcome_comparisons_v2.csv"
    if outcome_path.is_file():
        outcomes = pd.read_csv(outcome_path)
        require_columns(
            outcomes,
            {"metric", "difference_treatment_minus_control", "ci95_low", "ci95_high", "p_value"},
            outcome_path.name,
        )
        data["outcome_comparisons"] = outcomes
    else:
        data["outcome_comparisons"] = pd.DataFrame()

    data["orders"] = orders
    data["cities"] = sorted(orders["city"].dropna().unique().tolist())
    return data


try:
    data = load_data()
except Exception as exc:
    st.error(f"Public dashboard data could not be loaded: {exc}")
    st.info("Check that the aggregated files exist under `data/dashboard_public/`.")
    st.stop()

orders = data["orders"]
cities = data["cities"]

st.sidebar.title("🌙 Night Owl")
st.sidebar.caption("Public competition demo")
st.sidebar.divider()

min_date = orders["order_date"].min()
max_date = orders["order_date"].max()
selected_dates = st.sidebar.date_input(
    "Order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date, end_date = min_date, max_date

selected_cities = st.sidebar.multiselect("Cities", options=cities, default=cities)
if not selected_cities:
    st.sidebar.warning("Select at least one city.")
    st.stop()

filtered = orders[
    orders["order_date"].between(start_date, end_date)
    & orders["city"].isin(selected_cities)
].copy()

st.sidebar.divider()
st.sidebar.caption("Scope: delivered orders from 28 Sep to 22 Nov 2026")
st.sidebar.caption("Night: 00:00–03:59 IST")

st.title("🌙 ZIPTTO NIGHT OWL")
st.subheader("CFO Performance Dashboard")
st.markdown(
    "A decision-focused view of demand, service performance, unit economics "
    "and the delivery-fee experiment."
)
st.markdown(
    '<div class="public-banner"><b>Public competition demo</b> · '
    'Uses aggregated date × city × daypart data. No order-level or customer-level '
    'records are included.</div>',
    unsafe_allow_html=True,
)
st.caption(
    f"Showing {start_date:%d %b %Y} – {end_date:%d %b %Y} · "
    f"{len(selected_cities)} of {len(cities)} cities"
)

if filtered.empty:
    st.warning("No delivered orders match the selected filters.")
    st.stop()

# Aggregate metrics from additive public measures.
total_orders = int(filtered["orders"].sum())
gmv_total = float(filtered["gmv_sum"].sum())
net_gmv = float(filtered["net_gmv_sum"].sum())
on_time_count = float(filtered["on_time_count"].sum())
aov = gmv_total / total_orders if total_orders else float("nan")
night_orders = float(filtered.loc[filtered["period"] == NIGHT, "orders"].sum())
night_share = night_orders / total_orders * 100 if total_orders else 0.0
on_time_rate = on_time_count / total_orders * 100 if total_orders else 0.0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Delivered orders", f"{total_orders:,.0f}")
k2.metric("Net GMV", f"₹{net_gmv / 10_000_000:.2f} Cr")
k3.metric("AOV", f"₹{aov:,.2f}")
k4.metric("Night order share", f"{night_share:.2f}%")
k5.metric("On-time delivery", f"{on_time_rate:.2f}%")

st.caption(
    "AOV = delivered GMV before discount ÷ delivered orders. "
    "Net GMV = delivered GMV less linked refunded GMV. "
    "Rates are calculated from aggregated order and on-time counts."
)

tab_overview, tab_service, tab_economics, tab_experiment, tab_method = st.tabs(
    ["Executive overview", "Demand & service", "Unit economics", "Experiment", "Definitions & data"]
)

with tab_overview:
    left, right = st.columns([1.45, 1])
    with left:
        daily = (
            filtered.groupby("order_date", as_index=False, observed=False)
            .agg(orders=("orders", "sum"), net_gmv=("net_gmv_sum", "sum"))
        )
        fig = px.line(
            daily, x="order_date", y="orders", markers=True,
            title="Daily delivered orders",
            labels={"order_date": "Order date", "orders": "Delivered orders"},
        )
        fig.update_layout(height=350, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig, width="stretch")

    with right:
        city_gmv = (
            filtered.groupby("city", as_index=False)
            .agg(net_gmv=("net_gmv_sum", "sum"))
            .sort_values("net_gmv")
        )
        fig = px.bar(
            city_gmv, x="net_gmv", y="city", orientation="h",
            title="Net GMV by city",
            labels={"net_gmv": "Net GMV (₹)", "city": "City"},
            text_auto=",.0f",
        )
        fig.update_layout(height=350, margin=dict(l=10, r=10, t=55, b=10))
        st.plotly_chart(fig, width="stretch")

    segment = (
        filtered.groupby("period", as_index=False, observed=False)
        .agg(
            orders=("orders", "sum"),
            gmv_sum=("gmv_sum", "sum"),
            net_gmv=("net_gmv_sum", "sum"),
            on_time_count=("on_time_count", "sum"),
        )
    )
    segment["AOV (₹)"] = segment["gmv_sum"] / segment["orders"].replace(0, float("nan"))
    segment["On-time delivery (%)"] = (
        segment["on_time_count"] / segment["orders"].replace(0, float("nan")) * 100
    )
    segment = segment.sort_values("period").rename(
        columns={"period": "Daypart", "orders": "Orders", "net_gmv": "Net GMV (₹)"}
    )
    st.markdown("#### Daypart snapshot")
    st.dataframe(
        segment[["Daypart", "Orders", "AOV (₹)", "Net GMV (₹)", "On-time delivery (%)"]]
        .style.format({
            "Orders": "{:,.0f}", "AOV (₹)": "₹{:,.2f}",
            "Net GMV (₹)": "₹{:,.0f}", "On-time delivery (%)": "{:.2f}%",
        }),
        width="stretch", hide_index=True,
    )

with tab_service:
    c1, c2 = st.columns(2)
    with c1:
        period_orders = (
            filtered.groupby("period", as_index=False, observed=False)
            .agg(orders=("orders", "sum"))
        )
        fig = px.bar(
            period_orders, x="period", y="orders", color="period",
            title="Delivered orders by daypart",
            labels={"period": "Daypart", "orders": "Orders"},
            text_auto=",.0f",
        )
        fig.update_layout(showlegend=False, height=360)
        st.plotly_chart(fig, width="stretch")

    with c2:
        service = (
            filtered.groupby("period", as_index=False, observed=False)
            .agg(orders=("orders", "sum"), on_time_count=("on_time_count", "sum"))
        )
        service["on_time_pct"] = (
            service["on_time_count"] / service["orders"].replace(0, float("nan")) * 100
        )
        fig = px.bar(
            service, x="period", y="on_time_pct",
            title="On-time delivery by daypart",
            labels={"period": "Daypart", "on_time_pct": "On-time delivery (%)"},
            text_auto=".2f",
        )
        fig.update_layout(yaxis_range=[0, 100], height=360)
        st.plotly_chart(fig, width="stretch")

    city_service = (
        filtered.groupby("city", as_index=False)
        .agg(
            orders=("orders", "sum"),
            gmv_sum=("gmv_sum", "sum"),
            on_time_count=("on_time_count", "sum"),
        )
    )
    city_service["aov"] = city_service["gmv_sum"] / city_service["orders"]
    city_service["on_time_pct"] = city_service["on_time_count"] / city_service["orders"] * 100
    city_service = city_service.rename(
        columns={
            "city": "City", "orders": "Delivered orders",
            "aov": "AOV (₹)", "on_time_pct": "On-time delivery (%)",
        }
    )
    st.markdown("#### City service scorecard")
    st.dataframe(
        city_service[["City", "Delivered orders", "AOV (₹)", "On-time delivery (%)"]]
        .style.format({
            "Delivered orders": "{:,.0f}", "AOV (₹)": "₹{:,.2f}",
            "On-time delivery (%)": "{:.2f}%",
        }),
        width="stretch", hide_index=True,
    )

with tab_economics:
    st.markdown("### Contribution margin build-up")
    st.warning(
        "These figures use the saved full-period post-launch cost analysis. "
        "They are filtered by selected cities, but not recalculated for the selected "
        "date range. Refund treatment (reversing 22% of refunded GMV from goods margin) "
        "is a provisional assumption."
    )

    city_hourly = data["city_hourly"].copy()
    econ_source = city_hourly[city_hourly["city_order"].isin(selected_cities)].copy()
    econ = (
        econ_source.groupby("hour_band", as_index=False)
        .agg(
            orders=("orders", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            store_cost=("store_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            total_cm=("total_cm", "sum"),
        )
    )
    econ["cm_per_order"] = econ["total_cm"] / econ["orders"].replace(0, float("nan"))
    econ_order = ["00-04 Night", "06-22 Day", "22-24 Late Night"]
    econ["hour_band"] = pd.Categorical(econ["hour_band"], econ_order, ordered=True)
    econ = econ.sort_values("hour_band")

    def show_metric(frame: pd.DataFrame, column: str) -> str:
        if frame.empty or pd.isna(frame[column].iloc[0]):
            return "—"
        return f"₹{frame[column].iloc[0]:,.2f}"

    night_econ = econ[econ["hour_band"] == "00-04 Night"]
    day_econ = econ[econ["hour_band"] == "06-22 Day"]
    late_econ = econ[econ["hour_band"] == "22-24 Late Night"]
    m1, m2, m3 = st.columns(3)
    m1.metric("Night CM / order", show_metric(night_econ, "cm_per_order"))
    m2.metric("Day CM / order", show_metric(day_econ, "cm_per_order"))
    m3.metric("Late-night CM / order", show_metric(late_econ, "cm_per_order"))

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(
            econ, x="hour_band", y="cm_per_order", color="hour_band",
            title="Contribution margin per order",
            labels={"hour_band": "Daypart", "cm_per_order": "CM per order (₹)"},
            text_auto=".2f",
        )
        fig.add_hline(y=0, line_dash="dash", line_color="gray")
        fig.update_layout(showlegend=False, height=370)
        st.plotly_chart(fig, width="stretch")

    with c2:
        build = econ.melt(
            id_vars="hour_band",
            value_vars=["net_revenue", "rider_cost", "packaging_cost", "store_cost", "total_cm"],
            var_name="component", value_name="amount",
        )
        fig = px.bar(
            build, x="hour_band", y="amount", color="component",
            barmode="group", title="Aggregate contribution build-up",
            labels={"hour_band": "Daypart", "amount": "Amount (₹)", "component": "Component"},
        )
        fig.update_layout(height=370)
        st.plotly_chart(fig, width="stretch")

    city_night = econ_source[econ_source["hour_band"] == "00-04 Night"].copy()
    if not city_night.empty:
        city_night = city_night.sort_values("cm_per_order")
        fig = px.bar(
            city_night, x="cm_per_order", y="city_order", orientation="h",
            title="Night contribution margin per order by city",
            labels={"cm_per_order": "Night CM / order (₹)", "city_order": "City"},
            text_auto=".2f",
        )
        fig.add_vline(x=0, line_dash="dash", line_color="gray")
        fig.update_layout(height=350)
        st.plotly_chart(fig, width="stretch")

    econ_display = econ.rename(
        columns={
            "hour_band": "Daypart", "orders": "Orders",
            "net_revenue": "Net revenue (₹)", "rider_cost": "Rider cost (₹)",
            "packaging_cost": "Packaging (₹)", "store_cost": "Store cost (₹)",
            "total_cm": "Total contribution (₹)", "cm_per_order": "CM / order (₹)",
        }
    )
    st.dataframe(
        econ_display.style.format({
            "Orders": "{:,.0f}", "Net revenue (₹)": "₹{:,.0f}",
            "Rider cost (₹)": "₹{:,.0f}", "Packaging (₹)": "₹{:,.0f}",
            "Store cost (₹)": "₹{:,.0f}", "Total contribution (₹)": "₹{:,.0f}",
            "CM / order (₹)": "₹{:,.2f}",
        }),
        width="stretch", hide_index=True,
    )

with tab_experiment:
    st.markdown("### Delivery-fee waiver experiment")
    st.caption(
        "Full-period experiment results for assigned customers, including zero-order "
        "customers. These results are independent of the dashboard date and city filters."
    )

    exp = data["experiment"]
    group_econ = data["experiment_group_economics"]
    control = exp[exp["experiment_group"] == "control"]
    treatment = exp[exp["experiment_group"] == "free_delivery"]
    if not control.empty and not treatment.empty:
        control_rate = float(control["orders_per_user"].iloc[0])
        treatment_rate = float(treatment["orders_per_user"].iloc[0])
        lift = ((treatment_rate / control_rate) - 1) * 100 if control_rate else float("nan")
        a, b, c = st.columns(3)
        a.metric("Control night orders / user", f"{control_rate:.4f}")
        b.metric("Free-delivery night orders / user", f"{treatment_rate:.4f}")
        c.metric("Observed relative lift", f"{lift:+.2f}%")

    weekly = data["weekly_experiment"].sort_values("week")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=weekly["week"], y=weekly["control"],
                             mode="lines+markers", name="Control"))
    fig.add_trace(go.Scatter(x=weekly["week"], y=weekly["free_delivery"],
                             mode="lines+markers", name="Free delivery"))
    fig.update_layout(
        title="Night orders per assigned user by week",
        xaxis_title="Week since launch",
        yaxis_title="Night orders per assigned user",
        height=370,
    )
    st.plotly_chart(fig, width="stretch")

    st.markdown("#### Experiment group economics")
    st.caption(
        "Variable contribution margin is shown before shared fixed night-store costs."
    )
    group_display = group_econ[
        [
            "experiment_group", "assigned_users", "customers_with_any_order",
            "customers_with_night_order", "delivered_orders", "night_orders",
            "any_order_conversion", "night_order_conversion", "gmv_per_assigned_user",
            "variable_cm_per_assigned_user", "aggregate_variable_cm_per_order",
        ]
    ].rename(
        columns={
            "experiment_group": "Group", "assigned_users": "Assigned users",
            "customers_with_any_order": "Customers with any order",
            "customers_with_night_order": "Customers with night order",
            "delivered_orders": "Delivered orders", "night_orders": "Night orders",
            "any_order_conversion": "Any-order conversion",
            "night_order_conversion": "Night-order conversion",
            "gmv_per_assigned_user": "GMV / assigned user (₹)",
            "variable_cm_per_assigned_user": "Variable CM / assigned user (₹)",
            "aggregate_variable_cm_per_order": "Variable CM / order (₹)",
        }
    )
    st.dataframe(
        group_display.style.format({
            "Assigned users": "{:,.0f}", "Customers with any order": "{:,.0f}",
            "Customers with night order": "{:,.0f}", "Delivered orders": "{:,.0f}",
            "Night orders": "{:,.0f}", "Any-order conversion": "{:.2%}",
            "Night-order conversion": "{:.2%}", "GMV / assigned user (₹)": "₹{:,.2f}",
            "Variable CM / assigned user (₹)": "₹{:,.2f}",
            "Variable CM / order (₹)": "₹{:,.2f}",
        }),
        width="stretch", hide_index=True,
    )

    outcomes = data["outcome_comparisons"]
    if not outcomes.empty:
        labels = {
            "any_order_conversion": "Any-order conversion",
            "night_order_conversion": "Night-order conversion",
            "orders_per_assigned_user": "Orders per assigned user",
            "night_orders_per_assigned_user": "Night orders per assigned user",
            "aov_conditional_descriptive": "AOV among purchasers (descriptive)",
            "gmv_per_assigned_user": "GMV per assigned user",
            "net_revenue_before_refund_per_assigned_user": "Net revenue per assigned user (before refund adjustment)",
            "net_revenue_after_provisional_refunds_per_assigned_user": "Net revenue per assigned user (after provisional refund adjustment)",
            "variable_cm_per_assigned_user": "Variable CM per assigned user",
            "variable_cm_per_order_conditional": "Variable CM per order among purchasers (descriptive)",
        }
        outcomes["Outcome"] = outcomes["metric"].map(labels).fillna(outcomes["metric"])
        display = outcomes[
            ["Outcome", "difference_treatment_minus_control", "ci95_low", "ci95_high", "p_value"]
        ].rename(
            columns={
                "difference_treatment_minus_control": "Treatment − control",
                "ci95_low": "95% CI lower", "ci95_high": "95% CI upper",
                "p_value": "p-value",
            }
        )
        st.markdown("#### Statistical outcome comparisons")
        st.dataframe(
            display.style.format({
                "Treatment − control": "{:,.4f}", "95% CI lower": "{:,.4f}",
                "95% CI upper": "{:,.4f}", "p-value": "{:.4g}",
            }),
            width="stretch", hide_index=True,
        )
    else:
        st.info(
            "The public package currently includes group-level experiment summaries "
            "but not the aggregate confidence-interval comparison table."
        )

    st.info(
        "**Business takeaway:** Free delivery increased observed night-order frequency "
        "by 14.85%, but night-order conversion was not statistically significant. "
        "Variable contribution margin per assigned user was ₹7.75 lower in treatment. "
        "The evidence does not support a permanent blanket free-delivery policy.\n\n"
        "**Caveats:** Weekly comparisons are unadjusted for multiple testing. Refund "
        "accounting is provisional. Experiment variable margin excludes shared fixed "
        "night-store costs."
    )

with tab_method:
    st.markdown("### Definitions and data sources")
    st.markdown(
        """
        | Metric / concept | Definition used in this dashboard |
        |---|---|
        | Analysis period | Delivered orders from 28 September to 22 November 2026 |
        | Night order | Order placed from 00:00 through 03:59 IST |
        | Day | 04:00 through 21:59 IST |
        | Late night | 22:00 through 23:59 IST |
        | Net GMV | Delivered GMV minus linked refunded GMV |
        | AOV | Average delivered GMV per order, before discount |
        | On-time delivery | Delivered minutes less than or equal to promised minutes |
        | Gross goods margin | 22% of GMV less discount |
        | Net revenue | Gross goods margin plus delivery fee, adjusted provisionally for refunds |
        | Variable contribution margin | Net revenue less rider and packaging costs |
        | Full contribution margin | Variable contribution margin less applicable night-store fixed costs |
        | Experiment variable CM | Contribution before shared fixed night-store costs |
        """
    )

    st.markdown("#### Financial methodology and limitations")
    st.info(
        "**Refund treatment:** Reversing 22% of refunded GMV from goods margin is a "
        "provisional analytical assumption, not a confirmed accounting policy.\n\n"
        "**Fixed costs:** Night-store costs are ₹2,300 per night for each night-enabled "
        "store. These are included in full night contribution margin but excluded from "
        "randomized experiment-group variable CM because they are shared fixed costs.\n\n"
        "**Filter scope:** Date and city filters apply to demand and service metrics. "
        "Unit economics are full-period post-launch results filtered by city only. "
        "Experiment results are full-period results and are not affected by either filter."
    )

    st.markdown("#### Public data files")
    st.code(
        "\n".join([
            "daily_city_daypart.csv",
            "city_hourly_economics.csv",
            "experiment_summary.csv",
            "weekly_experiment_lift.csv",
            "experiment_validation_group_economics_v2.csv",
            "cleaning_summary.json",
            "public_data_audit.json",
            "experiment_validation_outcome_comparisons_v2.csv (optional)",
        ]),
        language="text",
    )

    st.markdown("#### Public aggregation audit")
    st.json(data["audit"])

    st.markdown("#### Cleaning pipeline summary")
    st.json(data["cleaning_summary"])
    st.caption(
        "The dashboard reads only pre-aggregated public outputs. It does not load "
        "raw orders, refund rows, customer identifiers, store identifiers or rider identifiers."
    )

st.divider()
st.caption(
    "Zippto Night Owl Analytics · Public competition demo · "
    "Aggregated data only · Figures are subject to documented accounting and experiment limitations."
)
