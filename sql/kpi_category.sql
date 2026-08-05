-- ============================================================
-- KPI: Category Performance
-- Project: RetailCo Analytics
-- Description: Revenue share, growth, and margin analysis
--              broken down by product category.
-- ============================================================

-- -----------------------------------------------------------
-- 1. Category Revenue Summary (Annual)
-- -----------------------------------------------------------
SELECT
    p.category,
    COUNT(DISTINCT oi.order_id)              AS total_orders,
    SUM(oi.quantity)                         AS units_sold,
    ROUND(SUM(oi.line_revenue), 2)           AS gross_revenue,
    ROUND(SUM(oi.line_revenue - oi.quantity * p.unit_cost), 2) AS gross_profit,
    ROUND(
        SUM(oi.line_revenue - oi.quantity * p.unit_cost)
        / SUM(oi.line_revenue) * 100, 2
    )                                        AS gp_margin_pct,
    ROUND(
        SUM(oi.line_revenue) * 100.0
        / SUM(SUM(oi.line_revenue)) OVER (), 2
    )                                        AS revenue_share_pct
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o   ON oi.order_id = o.order_id
WHERE o.status = 'Completed'
GROUP BY p.category
ORDER BY gross_revenue DESC;

-- -----------------------------------------------------------
-- 2. Monthly Category Trend
-- -----------------------------------------------------------
SELECT
    strftime('%Y-%m', o.order_date)  AS period,
    p.category,
    ROUND(SUM(oi.line_revenue), 2)   AS revenue,
    SUM(oi.quantity)                  AS units_sold
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o   ON oi.order_id = o.order_id
WHERE o.status = 'Completed'
GROUP BY period, p.category
ORDER BY period, revenue DESC;

-- -----------------------------------------------------------
-- 3. Top 10 Products by Revenue
-- -----------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity)                AS units_sold,
    ROUND(SUM(oi.line_revenue), 2)  AS total_revenue,
    ROUND(AVG(oi.unit_price), 2)    AS avg_selling_price,
    ROUND(
        SUM(oi.line_revenue) * 100.0
        / SUM(SUM(oi.line_revenue)) OVER (), 2
    )                               AS revenue_contribution_pct
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
JOIN orders o   ON oi.order_id = o.order_id
WHERE o.status = 'Completed'
GROUP BY p.product_id
ORDER BY total_revenue DESC
LIMIT 10;

-- -----------------------------------------------------------
-- 4. Category YoY Growth
-- -----------------------------------------------------------
WITH cat_annual AS (
    SELECT
        strftime('%Y', o.order_date) AS year,
        p.category,
        SUM(oi.line_revenue)          AS revenue
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    JOIN orders o   ON oi.order_id = o.order_id
    WHERE o.status = 'Completed'
    GROUP BY year, p.category
)
SELECT
    a.year,
    a.category,
    ROUND(a.revenue, 2)              AS current_revenue,
    ROUND(b.revenue, 2)              AS prior_revenue,
    ROUND(a.revenue - b.revenue, 2)  AS yoy_variance,
    ROUND((a.revenue - b.revenue) / b.revenue * 100, 2) AS yoy_growth_pct
FROM cat_annual a
LEFT JOIN cat_annual b
    ON a.category = b.category
    AND CAST(a.year AS INTEGER) = CAST(b.year AS INTEGER) + 1
ORDER BY a.year, yoy_growth_pct DESC;

-- -----------------------------------------------------------
-- 5. Return Rate by Category
-- -----------------------------------------------------------
SELECT
    p.category,
    COUNT(DISTINCT oi.order_id)    AS total_orders,
    COALESCE(COUNT(DISTINCT r.return_id), 0) AS total_returns,
    ROUND(
        COALESCE(COUNT(DISTINCT r.return_id), 0) * 100.0
        / COUNT(DISTINCT oi.order_id), 2
    )                              AS return_rate_pct,
    ROUND(COALESCE(SUM(r.refund_amount), 0), 2) AS total_refunds
FROM order_items oi
JOIN products p  ON oi.product_id = p.product_id
JOIN orders o    ON oi.order_id   = o.order_id
LEFT JOIN returns r ON r.order_id  = o.order_id
                    AND r.product_id = oi.product_id
WHERE o.status IN ('Completed', 'Returned')
GROUP BY p.category
ORDER BY return_rate_pct DESC;
