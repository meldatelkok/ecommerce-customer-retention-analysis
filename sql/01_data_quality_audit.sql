-- ============================================================================
-- 01_data_quality_audit.sql
-- Purpose: Validate table row counts, referential integrity, date range,
--          and order status distribution after Python ETL cleaning.
-- ============================================================================

-- 1. Table row counts
SELECT 'customers' AS table_name, COUNT(*) AS row_count FROM customers
UNION ALL
SELECT 'products',  COUNT(*) FROM products
UNION ALL
SELECT 'orders',    COUNT(*) FROM orders;

-- 2. Date range & order status distribution
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM orders), 2) AS pct_of_orders,
    ROUND(SUM(gross_revenue), 2) AS total_gross_revenue,
    ROUND(SUM(net_revenue), 2) AS total_net_revenue
FROM orders
GROUP BY order_status
ORDER BY order_count DESC;

-- 3. Referential integrity check (should return 0 orphan rows)
SELECT
    COUNT(*) AS orphan_orders
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN products  p ON o.product_id  = p.product_id
WHERE c.customer_id IS NULL
   OR p.product_id  IS NULL;
