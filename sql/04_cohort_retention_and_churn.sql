-- ============================================================================
-- 04_cohort_retention_and_churn.sql
-- Purpose: Acquisition cohort retention tracking & 90-day churn risk analysis
--          by acquisition channel.
-- ============================================================================

-- Query A: Acquisition Channel Repeat Rate & 90-Day Churn Risk
WITH snapshot AS (
    SELECT MAX(order_date) AS max_date FROM orders
),
customer_activity AS (
    SELECT
        o.customer_id,
        c.acquisition_channel,
        COUNT(DISTINCT o.order_id) AS delivered_orders,
        ROUND(SUM(o.net_revenue), 2) AS lifetime_revenue,
        CAST(JULIANDAY(s.max_date) - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS days_since_last_order
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    CROSS JOIN snapshot s
    WHERE o.order_status = 'Delivered'
    GROUP BY o.customer_id, c.acquisition_channel
)
SELECT
    acquisition_channel,
    COUNT(*) AS active_buyers,
    SUM(CASE WHEN delivered_orders >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
    ROUND(SUM(CASE WHEN delivered_orders >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_rate_pct,
    SUM(CASE WHEN days_since_last_order > 90 THEN 1 ELSE 0 END) AS churned_90d_customers,
    ROUND(SUM(CASE WHEN days_since_last_order > 90 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS churn_rate_90d_pct,
    ROUND(AVG(lifetime_revenue), 2) AS avg_clv_usd
FROM customer_activity
GROUP BY acquisition_channel
ORDER BY avg_clv_usd DESC;

-- Query B: Quarterly Acquisition Cohort Retention (Months 0, 1, 3, 6)
WITH first_orders AS (
    SELECT
        customer_id,
        MIN(order_date) AS first_order_date,
        STRFTIME('%Y', MIN(order_date)) || '-Q' ||
            ((CAST(STRFTIME('%m', MIN(order_date)) AS INTEGER) - 1) / 3 + 1) AS cohort_quarter
    FROM orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
),
order_offsets AS (
    SELECT
        f.cohort_quarter,
        o.customer_id,
        CAST((JULIANDAY(o.order_date) - JULIANDAY(f.first_order_date)) / 30.0 AS INTEGER) AS months_since_first
    FROM orders o
    JOIN first_orders f ON o.customer_id = f.customer_id
    WHERE o.order_status = 'Delivered'
)
SELECT
    cohort_quarter,
    COUNT(DISTINCT CASE WHEN months_since_first = 0 THEN customer_id END) AS m0_cohort_size,
    ROUND(COUNT(DISTINCT CASE WHEN months_since_first >= 1 AND months_since_first <= 3 THEN customer_id END) * 100.0
          / NULLIF(COUNT(DISTINCT CASE WHEN months_since_first = 0 THEN customer_id END), 0), 1) AS ret_1_3m_pct,
    ROUND(COUNT(DISTINCT CASE WHEN months_since_first >= 4 AND months_since_first <= 6 THEN customer_id END) * 100.0
          / NULLIF(COUNT(DISTINCT CASE WHEN months_since_first = 0 THEN customer_id END), 0), 1) AS ret_4_6m_pct,
    ROUND(COUNT(DISTINCT CASE WHEN months_since_first >= 7 AND months_since_first <= 12 THEN customer_id END) * 100.0
          / NULLIF(COUNT(DISTINCT CASE WHEN months_since_first = 0 THEN customer_id END), 0), 1) AS ret_7_12m_pct
FROM order_offsets
GROUP BY cohort_quarter
ORDER BY cohort_quarter;
