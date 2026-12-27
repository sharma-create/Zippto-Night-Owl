# Zippto Night Owl – Business Questions and Query Documentation

**Project:** Zippto Night Owl Analytics  
**Source dataset period:** 3 August 2026 – 22 November 2026
**Post-launch analysis period:** 28 September 2026 – 22 November 2026
**Night launch date:** 28 September 2026  
**Timezone:** IST  
**Data source:** Cleaned Zippto dataset

---

## Common analysis definitions

- Night orders: Orders placed between 00:00 and 03:59 IST.
- Post-launch orders: Orders placed on or after 28 September 2026, 00:00 IST.
- Day orders: Orders placed between 04:00 and 23:59 IST for Day-versus-Night comparisons.
- Cleaned orders: Delivered orders after removing duplicate and test orders, normalizing city names, and converting timestamps to IST.
- Net GMV: Delivered GMV minus refunded GMV.
- AOV: Average GMV per delivered order.
- CM: Contribution margin after applicable variable and store costs.

---

## Q1. How many delivered orders are present after cleaning?

**Calculation:**

Count all rows in the cleaned delivered-orders dataset.

```python
q1 = len(orders)
```

**Result:** 316,981 delivered orders.

**Validation:** The cleaned dataset contains only delivered orders and has no duplicate order IDs.

---

## Q2. What is net GMV by city since launch?

**Calculation:**

Net GMV = Delivered GMV − Refunded GMV.

Refunds are linked to their original delivered orders, and city attribution uses the original order's city.

```python
delivered_gmv = post.groupby("city")["gmv"].sum()

refunded_gmv = (
    post_refunds.groupby("original_city")["gmv"]
    .sum()
    .abs()
)

q2 = delivered_gmv.subtract(
    refunded_gmv, fill_value=0
).sort_values(ascending=False)
```

**Results:**

| City | Net GMV (₹) |
|---|---:|
| Bengaluru | 32,123,771.74 |
| Mumbai | 29,164,027.49 |
| Gurugram | 17,017,372.66 |
| Hyderabad | 16,815,852.52 |

**Highest net GMV city:** Bengaluru.

---

## Q3. What percentage of orders since launch are night orders?

**Calculation:**

Night order share = Night delivered orders / All post-launch delivered orders × 100.

```python
q3 = post["is_night"].mean() * 100
```

**Result:** 16.89%.

---

## Q4. What is the AOV for night and day orders?

**Calculation:**

AOV = Average GMV per delivered order.

```python
q4 = post.groupby("is_night")["gmv"].mean()
```

**Results:**

| Period | AOV (₹) |
|---|---:|
| Day | 575.30 |
| Night | 475.08 |

---

## Q5. What percentage of night and day orders are delivered on time?

**Calculation:**

An order is on time when delivered minutes are less than or equal to promised minutes.

```python
post["is_on_time"] = (
    post["delivered_minutes"]
    <= post["promised_minutes"]
)

q5 = post.groupby("is_night")["is_on_time"].mean() * 100
```

**Results:**

| Period | On-time delivery |
|---|---:|
| Day | 66.58% |
| Night | 80.31% |
**Note:** For this comparison, Day includes all non-night orders placed between 04:00 and 23:59 IST.
---

## Q6. What is contribution margin per night and day order?

**Calculation:**

Net revenue before refund adjustment:

22% × (GMV − Discount) + Delivery Fee.

Variable contribution margin:

Net Revenue − Rider Cost − Packaging Cost.

Night contribution margin additionally deducts the allocated night store cost.

```python
net_revenue = (
    gross_margin * (gmv - discount)
    + delivery_fee
    - gross_margin * refunded_gmv
)

variable_cm = (
    net_revenue
    - rider_cost
    - packaging_cost
)

contribution_margin = (
    variable_cm - allocated_store_cost
)
```

**Results:**

| Period | CM per order (₹) |
|---|---:|
| Day | 94.88 |
| Night | -24.36 |

**Accounting assumption:** The refund adjustment reverses 22% of refunded GMV from goods gross-margin contribution. The cost sheet does not explicitly specify refund accounting treatment, so this assumption requires confirmation.

**Store-cost validation:**

- Night-enabled stores: 16.
- Analysis nights: 56.
- Expected store-nights: 896.
- Zero-order store-nights: 0.
- Total night store cost: ₹2,060,800.

---

## Q7. Which city has the most negative night contribution margin per order?

**Calculation:**

Group night orders by city, include allocated night store costs, calculate total contribution margin, and divide by delivered night orders.

```python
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

q7 = night_city["cm_per_order"].idxmin()
```

**Results:**

| City | Night CM/order (₹) |
|---|---:|
| Bengaluru | -4.69 |
| Gurugram | -53.49 |
| Hyderabad | -54.67 |
| Mumbai | -12.34 |

**Answer:** Hyderabad.
---

## Q8. What is the night repeat rate?

**Calculation:**

Night repeat rate = Customers with at least two night orders / Customers with at least one night order × 100.

```python
night_customer_counts = (
    post[post["is_night"]]
    .groupby("customer_id")["order_id"]
    .count()
)

q8 = (
    (night_customer_counts >= 2).sum()
    / len(night_customer_counts)
    * 100
)
```

**Result:** 85.72%.

---

## Q9. What is the refund rate by GMV for night and day orders?

**Calculation:**

Refund rate = Refunded GMV / Delivered GMV × 100.

Refunds are classified using the original order's night/day category.

```python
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

night_refund_rate = (
    night_refunded_gmv / night_delivered_gmv * 100
)

day_refund_rate = (
    day_refunded_gmv / day_delivered_gmv * 100
)
```

**Results:**

| Period | Refund rate |
|---|---:|
| Night | 2.72% |
| Day | 1.81% |

---

## Q10. How many duplicate order rows were removed?

**Calculation:**

Count repeated order IDs after their first occurrence in the raw dataset.

```python
q10 = int(
    raw_orders["order_id"].duplicated().sum()
)
```

**Result:** 3,702 duplicate rows removed.

---

## Q11. How many raw rows had timestamps stamped in UTC?

**Calculation:**

Identify raw timestamps carrying the explicit UTC Z marker. The raw-data audit identified 102,224 such legacy POS timestamp rows.

```python
q11 = int(
    raw_orders["created_at"]
    .astype(str)
    .str.endswith("Z")
    .sum()
)
```

**Result:** 102,224 UTC-marked timestamp rows.

---

## Q12. How many night orders per assigned user were generated by free-delivery and control groups?

**Calculation:**

Night orders per assigned user = Total night orders in group / Total assigned users in group.

All assigned users are included, including users with zero night orders.

```python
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

free_rate = experiment_summary.loc[
    "free_delivery", "orders_per_user"
]

control_rate = experiment_summary.loc[
    "control", "orders_per_user"
]

lift = (
    (free_rate - control_rate)
    / control_rate
    * 100
)
```

**Results:**

| Group | Assigned users | Night orders | Orders per user |
|---|---:|---:|---:|
| Control | 20,902 | 13,589 | 0.6501 |
| Free delivery | 21,098 | 15,754 | 0.7467 |

**Observed relative lift:** +14.85%.

**Important:** This is the observed lift. Statistical significance, confidence intervals, and novelty-effect analysis are separate experiment-analysis requirements.

---

## Summary of findings

1. Bengaluru generated the highest post-launch net GMV.
2. Night orders represent 16.89% of post-launch delivered orders.
3. Night delivery has a higher on-time rate than day delivery.
4. Night contribution margin is negative at ₹24.36 per order.
5. Hyderabad has the most negative night contribution margin per order.
6. Night repeat rate is 85.72%.
7. Night refund rate is higher than day refund rate.
8. The free-delivery group shows an observed 14.85% increase in night orders per assigned user.

**Status:** The 12 business questions have been answered using the cleaned dataset. Experiment significance, confidence intervals and weekly treatment effects are documented separately in the experiment analysis. Refund accounting remains a provisional assumption pending confirmation of the source accounting treatment.
