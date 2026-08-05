-- ============================================================
-- KPI: Revenue Analysis
-- Project: RetailCo Analytics
-- Description: Monthly, quarterly, and annual revenue KPIs
--              including MoM variance and target tracking.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Monthly Revenue Summary
-- -----------------------------------------------------------
SELECT
    strftime('%Y', o.order_date)           AS year,
    strftime('%m', o.order_date)           AS month,
    strftime('%Y-%m', o.order_date)        AS period,
    COUNT(DISTINCT o.order_id)             AS total_orders,
    SUM(oi.line_revenue)                   AS gross_revenue,
    SUM(oi.line_revenue * (1 - o.discount_pct)) AS net_revenue,
    AVG(oi.line_revenue)                   AS avg_order_value,
    SUM(oi.line_revenue) - SUM(oi.quantity * p.unit_cost) AS gross_profit
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p     ON oi.product_id = p.product_id
WHERE o.status = 'Completed'
GROUP BY strftime('%Y-%m', o.order_date)
ORDER BY period;

-- -----------------------------------------------------------
-- 2. Month-over-Month Revenue Variance
-- -----------------------------------------------------------
WITH monthly AS (
    SELECT
        strftime('%Y-%m', order_date) AS period,
        SUM(oi.line_revenue)          AS revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status = 'Completed'
    GROUP BY period
)
SELECT
    period,
    revenue,
    LAG(revenue) OVER (ORDER BY period)   AS prev_revenue,
    revenue - LAG(revenue) OVER (ORDER BY period) AS mom_variance,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY period))
        / LAG(revenue) OVER (ORDER BY period) * 100, 2
    )                                     AS mom_pct_change
FROM monthly
ORDER BY period;

-- -----------------------------------------------------------
-- 3. Quarterly Revenue Rollup
-- -----------------------------------------------------------
SELECT
    strftime('%Y', o.order_date)                       AS year,
    'Q' || ((CAST(strftime('%m', o.order_date) AS INTEGER) - 1) / 3 + 1) AS quarter,
    ROUND(SUM(oi.line_revenue), 2)                     AS gross_revenue,
    ROUND(SUM(oi.line_revenue - oi.quantity * p.unit_cost), 2) AS gross_profit,
    ROUND(
        SUM(oi.line_revenue - oi.quantity * p.unit_cost)
        / SUM(oi.line_revenue) * 100, 2
    )                                                  AS gp_margin_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p     ON oi.product_id = p.product_id
WHERE o.status = 'Completed'
GROUP BY year, quarter
ORDER BY year, quarter;

-- -----------------------------------------------------------
-- 4. Annual Revenue vs Target
-- -----------------------------------------------------------
SELECT
    strftime('%Y', o.order_date) AS year,
    ROUND(SUM(oi.line_revenue), 2) AS actual_revenue,
    1800000.0                      AS target_revenue,
    ROUND(SUM(oi.line_revenue) - 1800000.0, 2) AS variance,
    ROUND(SUM(oi.line_revenue) / 1800000.0 * 100, 2) AS attainment_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY year;

-- -----------------------------------------------------------
-- 5. Discount Impact Analysis
-- -----------------------------------------------------------
SELECT
    strftime('%Y-%m', o.order_date)       AS period,
    COUNT(CASE WHEN o.discount_pct > 0 THEN 1 END) AS discounted_orders,
    COUNT(o.order_id)                     AS total_orders,
    ROUND(AVG(o.discount_pct) * 100, 2)  AS avg_discount_pct,
    ROUND(SUM(oi.quantity * oi.unit_price * o.discount_pct), 2) AS revenue_conceded
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status = 'Completed'
GROUP BY period
ORDER BY period;
