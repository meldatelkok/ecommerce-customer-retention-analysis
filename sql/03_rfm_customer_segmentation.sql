-- ============================================================================
-- 03_rfm_customer_segmentation.sql
-- Purpose: End-to-end RFM (Recency, Frequency, Monetary) scoring using SQL
--          CTEs and NTILE(5) window functions on delivered orders.
-- ============================================================================

WITH reference_date AS (
    SELECT MAX(order_date) AS snapshot_date FROM orders
),
customer_rfm_raw AS (
    SELECT
        o.customer_id,
        c.region,
        c.acquisition_channel,
        CAST(JULIANDAY(r.snapshot_date) - JULIANDAY(MAX(o.order_date)) AS INTEGER) AS recency_days,
        COUNT(DISTINCT o.order_id) AS frequency,
        ROUND(SUM(o.net_revenue), 2) AS monetary
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    CROSS JOIN reference_date r
    WHERE o.order_status = 'Delivered'
    GROUP BY o.customer_id, c.region, c.acquisition_channel
),
rfm_scores AS (
    SELECT
        *,
        -- Lower recency_days = better score (5 is most recent)
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC)     AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC)      AS m_score
    FROM customer_rfm_raw
),
rfm_segmented AS (
    SELECT
        *,
        (r_score || f_score || m_score) AS rfm_code,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 4                  THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score IN (2, 3)             THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1                   THEN 'New / Recent Buyers'
            WHEN r_score IN (2, 3) AND f_score >= 3             THEN 'At Risk'
            WHEN r_score <= 2 AND f_score IN (1, 2) AND m_score >= 3 THEN 'Hibernating High-Value'
            ELSE 'Lost / Low Engagement'
        END AS rfm_segment
    FROM rfm_scores
)
SELECT
    rfm_segment,
    COUNT(*) AS customer_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM rfm_segmented), 2) AS customer_share_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 2) AS avg_frequency,
    ROUND(AVG(monetary), 2) AS avg_clv_usd,
    ROUND(SUM(monetary), 2) AS total_revenue_usd,
    ROUND(SUM(monetary) * 100.0 / (SELECT SUM(monetary) FROM rfm_segmented), 2) AS revenue_share_pct
FROM rfm_segmented
GROUP BY rfm_segment
ORDER BY total_revenue_usd DESC;
