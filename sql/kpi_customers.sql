-- ============================================================
-- KPI: Customer Insights
-- Project: RetailCo Analytics
-- Description: Customer segmentation, LTV, repeat purchase,
--              and top customer ranking.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Customer Summary Metrics
-- -----------------------------------------------------------
SELECT
    COUNT(DISTINCT c.customer_id)       AS total_customers,
    COUNT(DISTINCT CASE WHEN o.order_date >= DATE('now', '-30 days')
          THEN c.customer_id END)       AS active_last_30d,
    COUNT(DISTINCT CASE WHEN cnt.order_count > 1
          THEN c.customer_id END)       AS repeat_customers,
    ROUND(
        COUNT(DISTINCT CASE WHEN cnt.order_count > 1 THEN c.customer_id END)
        * 100.0 / COUNT(DISTINCT c.customer_id), 2
    )                                   AS repeat_rate_pct
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.status = 'Completed'
LEFT JOIN (
    SELECT customer_id, COUNT(order_id) AS order_count
    FROM orders WHERE status = 'Completed'
    GROUP BY customer_id
) cnt ON c.customer_id = cnt.customer_id;

-- -----------------------------------------------------------
-- 2. Customer Lifetime Value (CLV)
-- -----------------------------------------------------------
SELECT
    c.customer_id,
    c.full_name,
    c.segment,
    c.city,
    COUNT(DISTINCT o.order_id)            AS total_orders,
    ROUND(SUM(oi.line_revenue), 2)        AS lifetime_value,
    ROUND(AVG(oi.line_revenue), 2)        AS avg_order_value,
    MIN(o.order_date)                     AS first_order_date,
    MAX(o.order_date)                     AS last_order_date,
    JULIANDAY(MAX(o.order_date))
    - JULIANDAY(MIN(o.order_date))        AS customer_tenure_days
FROM customers c
JOIN orders o      ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id   = oi.order_id
WHERE o.status = 'Completed'
GROUP BY c.customer_id
ORDER BY lifetime_value DESC
LIMIT 20;

-- -----------------------------------------------------------
-- 3. Segment Revenue Breakdown
-- -----------------------------------------------------------
SELECT
    c.segment,
    COUNT(DISTINCT c.customer_id)       AS customer_count,
    COUNT(DISTINCT o.order_id)          AS total_orders,
    ROUND(SUM(oi.line_revenue), 2)      AS total_revenue,
    ROUND(AVG(oi.line_revenue), 2)      AS avg_order_value,
    ROUND(
        SUM(oi.line_revenue) * 100.0
        / SUM(SUM(oi.line_revenue)) OVER (), 2
    )                                   AS revenue_share_pct
FROM customers c
JOIN orders o      ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id   = oi.order_id
WHERE o.status = 'Completed'
GROUP BY c.segment
ORDER BY total_revenue DESC;

-- -----------------------------------------------------------
-- 4. New vs Returning Customer Revenue (Monthly)
-- -----------------------------------------------------------
WITH first_orders AS (
    SELECT customer_id, MIN(order_date) AS first_order_date
    FROM orders WHERE status = 'Completed'
    GROUP BY customer_id
)
SELECT
    strftime('%Y-%m', o.order_date) AS period,
    SUM(CASE WHEN o.order_date = fo.first_order_date
             THEN oi.line_revenue ELSE 0 END)  AS new_customer_revenue,
    SUM(CASE WHEN o.order_date > fo.first_order_date
             THEN oi.line_revenue ELSE 0 END)  AS returning_customer_revenue,
    COUNT(DISTINCT CASE WHEN o.order_date = fo.first_order_date
             THEN o.customer_id END)           AS new_customers,
    COUNT(DISTINCT CASE WHEN o.order_date > fo.first_order_date
             THEN o.customer_id END)           AS returning_customers
FROM orders o
JOIN order_items oi ON o.order_id      = oi.order_id
JOIN first_orders fo ON o.customer_id  = fo.customer_id
WHERE o.status = 'Completed'
GROUP BY period
ORDER BY period;
