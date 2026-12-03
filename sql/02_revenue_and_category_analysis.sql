-- ============================================================================
-- 02_revenue_and_category_analysis.sql
-- Purpose: Monthly revenue trend with MoM growth (window functions) and
--          category-level revenue, margin, AOV, and return rate analysis.
-- ============================================================================

-- Query A: Monthly Revenue, Orders, AOV, and MoM Growth %
WITH monthly_metrics AS (
    SELECT
        STRFTIME('%Y-%m', order_date) AS year_month,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT customer_id) AS active_customers,
        ROUND(SUM(gross_revenue), 2) AS gross_revenue,
        ROUND(SUM(net_revenue), 2) AS net_revenue,
        ROUND(SUM(gross_profit), 2) AS gross_profit,
        ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN net_revenue END), 2) AS avg_order_value
    FROM orders
    GROUP BY STRFTIME('%Y-%m', order_date)
)
SELECT
    year_month,
    total_orders,
    active_customers,
    gross_revenue,
    net_revenue,
    gross_profit,
    avg_order_value,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (ORDER BY year_month)) * 100.0
        / NULLIF(LAG(net_revenue) OVER (ORDER BY year_month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_metrics
ORDER BY year_month;

-- Query B: Product Category Performance & Return Risk
SELECT
    p.category,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(o.quantity) AS units_sold,
    ROUND(SUM(o.gross_revenue), 2) AS gross_revenue,
    ROUND(SUM(o.net_revenue), 2) AS net_revenue,
    ROUND(SUM(o.gross_profit), 2) AS gross_profit,
    ROUND(SUM(o.gross_profit) * 100.0 / NULLIF(SUM(o.net_revenue), 0), 2) AS gross_margin_pct,
    ROUND(
        SUM(CASE WHEN o.order_status = 'Returned' THEN 1 ELSE 0 END) * 100.0
        / COUNT(*),
        2
    ) AS return_rate_pct
FROM orders o
JOIN products p ON o.product_id = p.product_id
GROUP BY p.category
ORDER BY net_revenue DESC;
