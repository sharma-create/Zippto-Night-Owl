# Zippto Night Owl — Unit Economics Report

## 1. Executive Summary

The night-delivery business is currently loss-making on a full
contribution-margin basis.

For the post-launch period from 28 September 2026 to
22 November 2026:

- Night orders: 29,343
- Night contribution margin: -₹714,893.05
- Night contribution margin per order: -₹24.36
- Day contribution margin per order: ₹94.88

The current night operating model should not be scaled without
improving its unit economics.

## 2. Analysis Scope

- Launch date: 28 September 2026
- Analysis end date: 22 November 2026
- Timezone: Asia/Kolkata (IST)
- Delivered orders are used for order-level unit economics.
- Night: 00:00–03:59 IST
- Day: all remaining hours (04:00–23:59 IST)

## 3. Source Cost Assumptions

| Cost component | Value |
|---|---:|
| Gross margin on goods | 22% |
| Packaging cost per order | ₹7 |
| Night store cost per enabled store-night | ₹2,300 |
| Rider cost, 00:00–04:00 | ₹58/order |
| Rider cost, 04:00–06:00 | ₹42/order |
| Rider cost, 06:00–22:00 | ₹34/order |
| Rider cost, 22:00–24:00 | ₹42/order |

These values are taken from the supplied cost sheet and
hourly rider-cost file.

## 4. Contribution Margin Methodology

### 4.1 Gross revenue from goods and delivery

Gross revenue is calculated as:

`0.22 × (GMV - Discount) + Delivery Fee`

### 4.2 Refund adjustment

The analysis links refund transactions to their original delivered
orders using the `-R` suffix convention.

The provisional refund adjustment is:

`22% × Refunded GMV`

Net revenue:

`Gross Revenue - Refund Adjustment`

This is a provisional accounting assumption. The supplied cost
sheet does not specify whether refunded delivery fees or the
treatment of discounts should also be reversed.

### 4.3 Variable contribution margin

`Variable CM = Net Revenue - Packaging Cost - Rider Cost`

### 4.4 Full contribution margin

For night orders:

`Full CM = Variable CM - Allocated Night Store Cost`

The ₹2,300 fixed store cost is allocated across each
night-enabled store's orders for each night.

Fixed costs for zero-order store-nights are included in total
night contribution margin.

## 5. Official Day vs Night Results

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Net revenue | ₹1,97,36,432.55 | ₹32,53,201.95 |
| Rider cost | ₹50,26,270.00 | ₹17,01,894.00 |
| Packaging cost | ₹10,10,681.00 | ₹2,05,401.00 |
| Store cost | ₹0 | ₹20,60,800.00 |
| Total contribution margin | ₹1,36,99,481.55 | -₹7,14,893.05 |
| CM per order | ₹94.88 | -₹24.36 |

The official Day category includes all orders outside 00:00–03:59,
including the 22:00–23:59 late-night period.

## 6. Hour-Band Economics

| Hour band | Orders | Total CM | CM/order |
|---|---:|---:|---:|
| 00:00–04:00 Night | 29,343 | -₹7,14,893.05 | -₹24.36 |
| 04:00–06:00 Early Morning | 0 | N/A | N/A |
| 06:00–22:00 Day | 129,727 | ₹1,24,14,379.56 | ₹95.70 |
| 22:00–24:00 Late Night | 14,656 | ₹12,85,102.00 | ₹87.68 |

There were zero delivered orders between 04:00 and 05:59 IST
during the post-launch analysis period. Therefore, early-morning
CM per order is not applicable.

The official Day category includes all non-night orders,
including the 22:00–23:59 late-night period.

## 7. City-Level Night Economics

| City | Night orders | Total night CM | CM/order |
|---|---:|---:|---:|
| Bengaluru | 10,070 | -₹47,252.86 | -₹4.69 |
| Mumbai | 8,973 | -₹1,10,717.87 | -₹12.34 |
| Gurugram | 5,239 | -₹2,80,221.90 | -₹53.49 |
| Hyderabad | 5,061 | -₹2,76,700.42 | -₹54.67 |

Hyderabad has the most negative night contribution margin per
order. Gurugram has the largest aggregate night contribution
loss among the four cities.

## 8. Night Store Fixed-Cost Audit

- Night-enabled stores: 16
- Night dates in analysis: 56
- Expected store-nights: 896
- Actual store-nights: 896
- Zero-order store-nights: 0
- Fixed cost per store-night: ₹2,300
- Total fixed store cost: ₹20,60,800

Calculation:

`16 × 56 × ₹2,300 = ₹20,60,800`

All expected store-nights are represented in the analysis.

## 9. Business Interpretation

1. Night delivery generates negative full contribution margin
   under the current cost structure.
2. Night rider cost is higher than the day rider cost.
3. Night store fixed costs add a substantial cost burden.
4. Hyderabad and Gurugram require particular attention because
   their night contribution margins per order are highly negative.
5. Bengaluru is closest to night-level break-even, but its
   contribution margin remains negative.

The business should investigate city-specific operating costs,
store utilization, rider efficiency and targeted pricing or
incentives before considering wider night expansion.

## 10. Limitations

1. Refund adjustment is provisional and uses 22% of refunded GMV.
2. The cost sheet does not specify the treatment of refunded
   delivery fees or discounts.
3. Shared night store costs are allocated across store-nights.
4. The analysis uses delivered orders for order-level economics.
5. These results describe the observed analysis period and are
   not a forecast of future performance.

## 11. Reproducibility

Run from the project root:

```powershell
python -m src.zippto.analyze_hourly_economics
