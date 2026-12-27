from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
LAUNCH_DATE = pd.Timestamp("2026-09-28")

NIGHT = "Night (00–04)"
DAY = "Day (04–22)"
LATE = "Late night (22–24)"
DAYPART_ORDER = [NIGHT, DAY, LATE]

st.set_page_config(
    page_title="Zippto Night Owl | CFO Dashboard",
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
    </style>
    """,
    unsafe_allow_html=True,
)

REQUIRED_FILES = {
    "orders": "delivered_orders.csv",
    "refunds": "refunds.csv",
    "city_hourly": "city_hourly_economics.csv",
    "experiment": "experiment_summary.csv",
    "weekly_experiment": "weekly_experiment_lift.csv",
    "experiment_group_economics": "experiment_validation_group_economics_v2.csv",
    "outcome_comparisons": "experiment_validation_outcome_comparisons_v2.csv",
    "cleaning_summary": "cleaning_summary.json",
}


def require_columns(frame: pd.DataFrame, columns: set[str], filename: str) -> None:
    missing = sorted(columns - set(frame.columns))
    if missing:
        raise ValueError(f"{filename} is missing columns: {', '.join(missing)}")


@st.cache_data(show_spinner="Loading Zippto datasets...")
def load_data() -> dict:
    missing = [
        name for name in REQUIRED_FILES.values()
        if not (DATA / name).is_file()
    ]
    if missing:
        raise FileNotFoundError(
            "Missing processed files: " + ", ".join(missing)
            + ". Run the cleaning and analysis scripts first."
        )

    data = {}
    for key, filename in REQUIRED_FILES.items():
        path = DATA / filename
        if filename.endswith(".json"):
            data[key] = json.loads(path.read_text(encoding="utf-8"))
        else:
            data[key] = pd.read_csv(path)

    orders = data["orders"].copy()
    refunds = data["refunds"].copy()

    require_columns(
        orders,
        {
            "order_id", "city", "created_at_ist", "gmv", "discount",
            "delivered_minutes", "promised_minutes",
        },
        "delivered_orders.csv",
    )
    require_columns(refunds, {"original_order_id", "gmv"}, "refunds.csv")
    require_columns(
        data["city_hourly"],
        {
            "city_order", "hour_band", "orders", "net_revenue", "rider_cost",
            "store_cost", "packaging_cost", "total_cm", "cm_per_order",
        },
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
        {
            "experiment_group", "assigned_users", "customers_with_any_order",
            "customers_with_night_order", "delivered_orders", "night_orders",
            "any_order_conversion", "night_order_conversion", "gmv_per_assigned_user",
            "variable_cm_per_assigned_user", "aggregate_variable_cm_per_order",
        },
        "experiment_validation_group_economics_v2.csv",
    )
    require_columns(
        data["outcome_comparisons"],
        {
            "metric", "difference_treatment_minus_control", "ci95_low",
            "ci95_high", "p_value",
        },
        "experiment_validation_outcome_comparisons_v2.csv",
    )

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"], errors="coerce"
    )
    for col in ["gmv", "discount", "delivered_minutes", "promised_minutes"]:
        orders[col] = pd.to_numeric(orders[col], errors="coerce")

    orders = orders.dropna(subset=["created_at_ist", "gmv", "discount"]).copy()
    orders = orders[orders["created_at_ist"] >= LAUNCH_DATE].copy()

    refunds["original_order_id"] = refunds["original_order_id"].astype(str)
    refunds["gmv"] = (
        pd.to_numeric(refunds["gmv"], errors="coerce").fillna(0).abs()
    )
    refund_totals = refunds.groupby("original_order_id")["gmv"].sum()
    orders["refunded_gmv"] = (
        orders["order_id"].astype(str).map(refund_totals).fillna(0)
    )
    orders["net_gmv"] = orders["gmv"] - orders["refunded_gmv"]

    orders["hour"] = orders["created_at_ist"].dt.hour
    orders["period"] = DAY
    orders.loc[orders["hour"].between(0, 3), "period"] = NIGHT
    orders.loc[orders["hour"].between(22, 23), "period"] = LATE
    orders["order_date"] = orders["created_at_ist"].dt.date
    orders["is_on_time"] = (
        orders["delivered_minutes"].notna()
        & orders["promised_minutes"].notna()
        & (orders["delivered_minutes"] <= orders["promised_minutes"])
    )

    data["orders"] = orders
    data["cities"] = sorted(orders["city"].dropna().unique().tolist())
    return data


try:
    data = load_data()
except Exception as exc:
    st.error(f"Dashboard data could not be loaded: {exc}")
    st.info("Check the files under `data/processed/` and rerun the required scripts.")
    st.stop()

orders = data["orders"]
cities = data["cities"]

# Sidebar filters
st.sidebar.title("🌙 Night Owl")
st.sidebar.caption("CFO performance workspace")
st.sidebar.divider()

min_date = orders["created_at_ist"].min().date()
max_date = orders["created_at_ist"].max().date()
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

selected_cities = st.sidebar.multiselect(
    "Cities", options=cities, default=cities
)
if not selected_cities:
    st.sidebar.warning("Select at least one city.")
    st.stop()

filtered = orders[
    orders["order_date"].between(start_date, end_date)
    & orders["city"].isin(selected_cities)
].copy()

st.sidebar.divider()
st.sidebar.caption("Scope: delivered orders since 28 Sep 2026")
st.sidebar.caption("Night definition: 00:00–03:59 IST")

# Header and top-level KPIs
st.title("🌙 ZIPTTO NIGHT OWL")
st.subheader("CFO Performance Dashboard")
st.markdown(
    "A decision-focused view of demand, service performance, unit economics "
    "and the delivery-fee experiment."
)
st.caption(
    f"Showing {start_date:%d %b %Y} – {end_date:%d %b %Y} · "
    f"{len(selected_cities)} of {len(cities)} cities"
)

if filtered.empty:
    st.warning("No delivered orders match the selected filters.")
    st.stop()

total_orders = len(filtered)
net_gmv = filtered["net_gmv"].sum()
aov = filtered["gmv"].mean()
night_share = filtered["period"].eq(NIGHT).mean() * 100
on_time_rate = filtered["is_on_time"].mean() * 100

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Delivered orders", f"{total_orders:,.0f}")
k2.metric("Net GMV", f"₹{net_gmv:,.0f}")
k3.metric("AOV", f"₹{aov:,.2f}")
k4.metric("Night order share", f"{night_share:.2f}%")
k5.metric("On-time delivery", f"{on_time_rate:.2f}%")

st.caption(
    "Net GMV = delivered GMV less linked refunded GMV. "
    "AOV = average delivered GMV per order before discount, following Q4."
)

tab_overview, tab_service, tab_economics, tab_experiment, tab_method = st.tabs(
    ["Executive overview", "Demand & service", "Unit economics", "Experiment", "Definitions & data"]
)

# Executive overview
with tab_overview:
    left, right = st.columns([1.45, 1])
    with left:
        daily = (
            filtered.groupby("order_date")
            .agg(orders=("order_id", "count"))
            .reset_index()
        )
        daily["order_date"] = pd.to_datetime(daily["order_date"])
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
            .agg(net_gmv=("net_gmv", "sum"))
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
        filtered.groupby("period", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_gmv=("gmv", "mean"),
            net_gmv=("net_gmv", "sum"),
            on_time_pct=("is_on_time", "mean"),
        )
    )
    segment["on_time_pct"] *= 100
    segment["period"] = pd.Categorical(
        segment["period"], DAYPART_ORDER, ordered=True
    )
    segment = segment.sort_values("period").rename(
        columns={
            "period": "Daypart", "orders": "Orders", "avg_gmv": "AOV (₹)",
            "net_gmv": "Net GMV (₹)", "on_time_pct": "On-time delivery (%)",
        }
    )
    st.markdown("#### Daypart snapshot")
    st.dataframe(
        segment.style.format(
            {
                "Orders": "{:,.0f}", "AOV (₹)": "₹{:,.2f}",
                "Net GMV (₹)": "₹{:,.0f}", "On-time delivery (%)": "{:.2f}%",
            }
        ),
        width="stretch", hide_index=True,
    )

# Demand and service
with tab_service:
    c1, c2 = st.columns(2)
    with c1:
        period_orders = (
            filtered.groupby("period", as_index=False)
            .agg(orders=("order_id", "count"))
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
            filtered.groupby("period", as_index=False)
            .agg(on_time_pct=("is_on_time", "mean"))
        )
        service["on_time_pct"] *= 100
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
            orders=("order_id", "count"),
            aov=("gmv", "mean"),
            on_time_pct=("is_on_time", "mean"),
        )
    )
    city_service["on_time_pct"] *= 100
    city_service = city_service.rename(
        columns={
            "city": "City", "orders": "Delivered orders",
            "aov": "AOV (₹)", "on_time_pct": "On-time delivery (%)",
        }
    )
    st.markdown("#### City service scorecard")
    st.dataframe(
        city_service.style.format(
            {
                "Delivered orders": "{:,.0f}", "AOV (₹)": "₹{:,.2f}",
                "On-time delivery (%)": "{:.2f}%",
            }
        ),
        width="stretch", hide_index=True,
    )

# Unit economics
with tab_economics:
    st.markdown("### Contribution margin build-up")
    st.warning(
        "These figures use the saved post-launch cost analysis and are not "
        "recalculated for the date-range filter. The refund treatment "
        "(reversing 22% of refunded GMV from goods margin) is provisional."
    )

    city_hourly = data["city_hourly"].copy()
    econ_source = city_hourly[
        city_hourly["city_order"].isin(selected_cities)
    ].copy()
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
    econ["cm_per_order"] = (
        econ["total_cm"] / econ["orders"].replace(0, float("nan"))
    )
    econ_order = ["00-04 Night", "06-22 Day", "22-24 Late Night"]
    econ["hour_band"] = pd.Categorical(
        econ["hour_band"], econ_order, ordered=True
    )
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
            value_vars=[
                "net_revenue", "rider_cost", "packaging_cost",
                "store_cost", "total_cm",
            ],
            var_name="component", value_name="amount",
        )
        fig = px.bar(
            build, x="hour_band", y="amount", color="component",
            barmode="group", title="Aggregate contribution build-up",
            labels={
                "hour_band": "Daypart", "amount": "Amount (₹)",
                "component": "Component",
            },
        )
        fig.update_layout(height=370)
        st.plotly_chart(fig, width="stretch")

    city_night = econ_source[
        econ_source["hour_band"] == "00-04 Night"
    ].copy()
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
        econ_display.style.format(
            {
                "Orders": "{:,.0f}", "Net revenue (₹)": "₹{:,.0f}",
                "Rider cost (₹)": "₹{:,.0f}", "Packaging (₹)": "₹{:,.0f}",
                "Store cost (₹)": "₹{:,.0f}",
                "Total contribution (₹)": "₹{:,.0f}",
                "CM / order (₹)": "₹{:,.2f}",
            }
        ),
        width="stretch", hide_index=True,
    )

# Experiment
with tab_experiment:
    st.markdown("### Delivery-fee waiver experiment")
    st.caption(
        "Customer-level comparisons use assigned customers, including zero-order "
        "customers. The outcome table reports saved confidence intervals and p-values."
    )

    exp = data["experiment"]
    group_econ = data["experiment_group_economics"]
    comparisons = data["outcome_comparisons"].copy()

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
    fig.add_trace(go.Scatter(
        x=weekly["week"], y=weekly["control"],
        mode="lines+markers", name="Control",
    ))
    fig.add_trace(go.Scatter(
        x=weekly["week"], y=weekly["free_delivery"],
        mode="lines+markers", name="Free delivery",
    ))
    fig.update_layout(
        title="Night orders per assigned user by week",
        xaxis_title="Week since launch",
        yaxis_title="Night orders per assigned user",
        height=370,
    )
    st.plotly_chart(fig, width="stretch")
    st.markdown("#### Weekly treatment effect with 95% confidence intervals")

    weekly_effects = pd.DataFrame([
        {"Week": 1, "Effect": 0.029029, "CI lower": 0.022237, "CI upper": 0.035820, "p-value": 5.440403e-17},
        {"Week": 2, "Effect": 0.021449, "CI lower": 0.014909, "CI upper": 0.027989, "p-value": 1.293495e-10},
        {"Week": 3, "Effect": 0.010253, "CI lower": 0.003652, "CI upper": 0.016854, "p-value": 0.002332},
        {"Week": 4, "Effect": 0.011400, "CI lower": 0.005114, "CI upper": 0.017685, "p-value": 0.000378},
        {"Week": 5, "Effect": 0.008166, "CI lower": 0.001854, "CI upper": 0.014479, "p-value": 0.011230},
        {"Week": 6, "Effect": 0.010192, "CI lower": 0.003811, "CI upper": 0.016573, "p-value": 0.001744},
        {"Week": 7, "Effect": 0.006112, "CI lower": -0.000306, "CI upper": 0.012530, "p-value": 0.061950},
        {"Week": 8, "Effect": -0.000024, "CI lower": -0.006317, "CI upper": 0.006268, "p-value": 0.993956},
    ])

    st.dataframe(
        weekly_effects.style.format({
            "Effect": "{:.4f}",
            "CI lower": "{:.4f}",
            "CI upper": "{:.4f}",
            "p-value": "{:.4g}",
        }),
        width="stretch",
        hide_index=True,
    )

    st.caption(
        "Effect = treatment minus control night orders per assigned user per week. "
        "Confidence intervals and p-values are unadjusted for multiple weekly comparisons. "
        "The joint treatment-by-week interaction test was significant (p < 0.001)."
    )

    st.info(
    "**Business takeaway:** Free delivery increased night-order frequency "
    "initially, but the incremental effect weakened over the eight-week period "
    "and was no longer statistically distinguishable from zero in Weeks 7–8. "
    "Meanwhile, variable contribution margin per assigned user was ₹7.75 "
    "lower in the treatment group. A permanent free-delivery policy is "
    "therefore not supported by the current evidence.\n\n"
    "**Caveat:** Weekly confidence intervals and p-values are unadjusted "
    "for multiple comparisons. The margin comparison uses a provisional "
    "refund adjustment and variable contribution margin. It does not "
    "represent full profitability after allocating shared fixed night-store costs."
    )
    st.markdown("#### Experiment group economics")
    st.caption(
        "This table uses variable contribution margin. Shared fixed night-store "
        "costs are not allocated to randomized groups."
    )
    group_display = group_econ[
        [
            "experiment_group", "assigned_users", "customers_with_any_order",
            "customers_with_night_order", "delivered_orders", "night_orders",
            "any_order_conversion", "night_order_conversion",
            "gmv_per_assigned_user", "variable_cm_per_assigned_user",
            "aggregate_variable_cm_per_order",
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
        group_display.style.format(
            {
                "Assigned users": "{:,.0f}",
                "Customers with any order": "{:,.0f}",
                "Customers with night order": "{:,.0f}",
                "Delivered orders": "{:,.0f}", "Night orders": "{:,.0f}",
                "Any-order conversion": "{:.2%}",
                "Night-order conversion": "{:.2%}",
                "GMV / assigned user (₹)": "₹{:,.2f}",
                "Variable CM / assigned user (₹)": "₹{:,.2f}",
                "Variable CM / order (₹)": "₹{:,.2f}",
            }
        ),
        width="stretch", hide_index=True,
    )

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
    comparisons["Outcome"] = comparisons["metric"].map(labels).fillna(comparisons["metric"])
    comparison_display = comparisons[
        [
            "Outcome", "difference_treatment_minus_control",
            "ci95_low", "ci95_high", "p_value",
        ]
    ].rename(
        columns={
            "difference_treatment_minus_control": "Treatment − control",
            "ci95_low": "95% CI lower", "ci95_high": "95% CI upper",
            "p_value": "p-value",
        }
    )
    st.markdown("#### Statistical outcome comparisons")
    st.dataframe(
        comparison_display.style.format(
            {
                "Treatment − control": "{:,.4f}",
                "95% CI lower": "{:,.4f}",
                "95% CI upper": "{:,.4f}",
                "p-value": "{:.4g}",
            }
        ),
        width="stretch", hide_index=True,
    )
    st.info(
        "Interpretation: free delivery increased observed night orders per assigned "
        "user, but the night-order conversion difference was not statistically "
        "significant in the saved comparison. Variable contribution margin per "
        "assigned user was lower in treatment. Refund accounting remains provisional; "
        "conditional AOV and per-order comparisons are descriptive."
    )


# Definitions and sources
with tab_method:
    st.markdown("### Definitions and data sources")
    st.markdown(
        """
        | Metric / concept | Definition used in this dashboard |
        |---|---|
        | Analysis period | Delivered orders on or after 28 September 2026 |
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
        "**Refund treatment:** Refund rows are linked to their original delivered "
        "orders. The cost sheet does not explicitly specify refund treatment. "
        "Therefore, reversing 22% of refunded GMV from goods margin is a provisional "
        "analytical assumption, not a confirmed accounting policy.\n\n"
        "**Fixed costs:** Night-store costs are ₹2,300 per night for each "
        "night-enabled store. These costs are included in full night contribution "
        "margin but excluded from randomized experiment-group variable CM because "
        "they are shared fixed costs.\n\n"
        "**Dashboard scope:** The unit-economics figures use saved post-launch "
        "analysis outputs and are not recalculated when the dashboard date filter "
        "changes."
    )

    st.markdown("#### Source files")
    st.code(
        "\n".join(REQUIRED_FILES[key] for key in REQUIRED_FILES),
        language="text",
    )

    st.markdown("#### Cleaning pipeline summary")
    st.json(data["cleaning_summary"])

    st.caption(
        "UTC-marked Z timestamps were converted to IST. City spellings were "
        "standardized, duplicate and test orders were removed, and refund rows "
        "were linked to original delivered orders. "
        "This dashboard reads saved processed outputs; it does not modify raw "
        "data or rerun the cleaning and analytical pipelines."
    )


st.divider()
st.caption(
    "Zippto Night Owl Analytics · Internal analytical dashboard · "
    "Figures are subject to the documented accounting and experiment limitations."
)
