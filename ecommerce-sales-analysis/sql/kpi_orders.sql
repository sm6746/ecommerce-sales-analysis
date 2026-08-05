-- ============================================================
-- KPI: Orders Analysis
-- Project: RetailCo Analytics
-- Description: Order volume, AOV, fulfillment rate, and
--              cancellation metrics.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Monthly Orders Summary
-- -----------------------------------------------------------
SELECT
    strftime('%Y-%m', o.order_date)        AS period,
    COUNT(DISTINCT o.order_id)             AS total_orders,
    COUNT(CASE WHEN o.status = 'Completed'  THEN 1 END) AS completed_orders,
    COUNT(CASE WHEN o.status = 'Cancelled'  THEN 1 END) AS cancelled_orders,
    COUNT(CASE WHEN o.status = 'Returned'   THEN 1 END) AS returned_orders,
    COUNT(CASE WHEN o.status = 'Pending'    THEN 1 END) AS pending_orders,
    ROUND(
        COUNT(CASE WHEN o.status = 'Completed' THEN 1 END) * 100.0
        / COUNT(o.order_id), 2
    )                                      AS fulfillment_rate_pct,
    ROUND(SUM(oi.line_revenue) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY period
ORDER BY period;

-- -----------------------------------------------------------
-- 2. Average Order Value Trend
-- -----------------------------------------------------------
SELECT
    strftime('%Y-%m', o.order_date) AS period,
    ROUND(SUM(oi.line_revenue) / COUNT(DISTINCT o.order_id), 2) AS aov,
    120.0                           AS aov_target,
    ROUND(
        (SUM(oi.line_revenue) / COUNT(DISTINCT o.order_id)) - 120.0, 2
    )                               AS aov_variance
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY period
ORDER BY period;

-- -----------------------------------------------------------
-- 3. Order Fulfillment Lead Time
-- -----------------------------------------------------------
SELECT
    strftime('%Y-%m', o.order_date) AS period,
    ROUND(AVG(
        JULIANDAY(o.ship_date) - JULIANDAY(o.order_date)
    ), 1)                           AS avg_days_to_ship,
    MIN(
        JULIANDAY(o.ship_date) - JULIANDAY(o.order_date)
    )                               AS min_days_to_ship,
    MAX(
        JULIANDAY(o.ship_date) - JULIANDAY(o.order_date)
    )                               AS max_days_to_ship
FROM orders o
WHERE o.status = 'Completed'
  AND o.ship_date IS NOT NULL
GROUP BY period
ORDER BY period;

-- -----------------------------------------------------------
-- 4. Payment Method Split
-- -----------------------------------------------------------
SELECT
    o.payment_method,
    COUNT(DISTINCT o.order_id)   AS total_orders,
    ROUND(SUM(oi.line_revenue), 2) AS total_revenue,
    ROUND(
        COUNT(DISTINCT o.order_id) * 100.0
        / SUM(COUNT(DISTINCT o.order_id)) OVER (), 2
    )                            AS order_share_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY o.payment_method
ORDER BY total_orders DESC;

-- -----------------------------------------------------------
-- 5. Orders by Region
-- -----------------------------------------------------------
SELECT
    o.shipping_region,
    COUNT(DISTINCT o.order_id)     AS total_orders,
    ROUND(SUM(oi.line_revenue), 2) AS total_revenue,
    ROUND(AVG(oi.line_revenue), 2) AS avg_order_value
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY o.shipping_region
ORDER BY total_revenue DESC;
