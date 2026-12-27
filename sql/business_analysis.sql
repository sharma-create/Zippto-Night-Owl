-- Zippto Night Owl Analytics
-- Reproducible business analysis using DuckDB.
-- Run from the project root: D:\zippto-night-owl

-- ============================================================
-- 1. CITY-WISE NET GMV SINCE NIGHT OWL LAUNCH
-- Refund GMV is negative, so add it to delivered GMV.
-- ============================================================

WITH delivered AS (
    SELECT
        order_id,
        city,
        created_at_ist,
        gmv
    FROM read_csv_auto('data/processed/delivered_orders.csv')
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
refunds_by_order AS (
    SELECT
        original_order_id,
        SUM(gmv) AS refund_gmv
    FROM read_csv_auto('data/processed/refunds.csv')
    GROUP BY original_order_id
)
SELECT
    d.city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(d.gmv), 2) AS delivered_gmv,
    ROUND(SUM(COALESCE(r.refund_gmv, 0)), 2) AS refund_gmv,
    ROUND(SUM(d.gmv) + SUM(COALESCE(r.refund_gmv, 0)), 2)
        AS net_gmv
FROM delivered d
LEFT JOIN refunds_by_order r
    ON d.order_id = r.original_order_id
GROUP BY d.city
ORDER BY net_gmv DESC;


-- ============================================================
-- 2. DEMAND AND AOV BY HOUR BAND
-- AOV uses delivered GMV, not GMV minus discount.
-- ============================================================

WITH orders AS (
    SELECT
        order_id,
        gmv,
        created_at_ist,
        CASE
            WHEN EXTRACT(HOUR FROM created_at_ist) < 4
                THEN 'Night'
            WHEN EXTRACT(HOUR FROM created_at_ist) < 6
                THEN 'Early Morning'
            WHEN EXTRACT(HOUR FROM created_at_ist) < 22
                THEN 'Day'
            ELSE 'Late Night'
        END AS hour_band
    FROM read_csv_auto('data/processed/delivered_orders.csv')
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT
    hour_band,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS aov
FROM orders
GROUP BY hour_band
ORDER BY
    CASE hour_band
        WHEN 'Night' THEN 1
        WHEN 'Early Morning' THEN 2
        WHEN 'Day' THEN 3
        WHEN 'Late Night' THEN 4
    END;


-- ============================================================
-- 3. NIGHT REPEAT CUSTOMER RATE
-- Repeat customer = customer with at least two delivered
-- night orders during the post-launch analysis period.
-- ============================================================

WITH night_customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM read_csv_auto('data/processed/delivered_orders.csv')
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM created_at_ist) < 4
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
        / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_customer_rate_pct
FROM night_customer_orders;


-- ============================================================
-- 4. EXPERIMENT: INTENTION-TO-TREAT CUSTOMER OUTCOMES
-- Retain every assigned customer, including customers with
-- zero post-assignment orders.
-- ============================================================

WITH assignments AS (
    SELECT
        customer_id,
        experiment_group,
        assigned_at
    FROM read_csv_auto('data/processed/experiment_assignment.csv')
),
customer_outcomes AS (
    SELECT
        a.customer_id,
        a.experiment_group,
        COUNT(o.order_id) AS total_orders,
        COUNT(o.order_id) FILTER (
            WHERE EXTRACT(HOUR FROM o.created_at_ist) < 4
        ) AS night_orders,
        COALESCE(SUM(o.gmv), 0) AS total_gmv
    FROM assignments a
    LEFT JOIN read_csv_auto('data/processed/delivered_orders.csv') o
        ON a.customer_id = o.customer_id
       AND o.created_at_ist >= CAST(a.assigned_at AS TIMESTAMP)
    GROUP BY a.customer_id, a.experiment_group
)
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(total_orders) AS delivered_orders,
    ROUND(AVG(total_orders), 4) AS orders_per_assigned_user,
    ROUND(AVG(night_orders), 4) AS night_orders_per_assigned_user,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE night_orders > 0)
        / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_conversion_pct,
    ROUND(AVG(total_gmv), 2) AS gmv_per_assigned_user
FROM customer_outcomes
GROUP BY experiment_group
ORDER BY experiment_group;
