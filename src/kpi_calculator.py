"""
E-Commerce Sales Analysis
src/kpi_calculator.py

Automated KPI computation engine.
Runs all SQL-based KPI queries and returns structured results
as a dictionary of DataFrames, ready for report generation.
"""

import yaml
import pandas as pd
from src.db_engine import DBEngine


with open("config/config.yaml") as f:
    cfg = yaml.safe_load(f)

CURRENCY = cfg["reporting"]["currency_symbol"]
TARGETS  = cfg["kpis"]


# ─── KPI Calculator ──────────────────────────────────────────────────────────

class KPICalculator:
    """
    Orchestrates all KPI queries against the e-commerce database.
    Returns a structured dict of DataFrames for each KPI domain.
    """

    def __init__(self, engine: DBEngine):
        self.db = engine

    # ──────────────────────────── REVENUE ────────────────────────────────────

    def monthly_revenue(self) -> pd.DataFrame:
        sql = """
        SELECT
            strftime('%Y-%m', o.order_date)        AS period,
            strftime('%Y',    o.order_date)        AS year,
            CAST(strftime('%m', o.order_date) AS INTEGER) AS month_num,
            COUNT(DISTINCT o.order_id)             AS total_orders,
            ROUND(SUM(oi.line_revenue), 2)         AS gross_revenue,
            ROUND(SUM(oi.line_revenue * (1 - o.discount_pct)), 2) AS net_revenue,
            ROUND(AVG(oi.line_revenue / CAST(oi.quantity AS REAL)), 2) AS aov,
            ROUND(SUM(oi.line_revenue - oi.quantity * p.unit_cost), 2) AS gross_profit
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.status = 'Completed'
        GROUP BY period
        ORDER BY period
        """
        df = self.db.query_df(sql)
        if df.empty:
            return df

        # MoM calculations
        df["prev_revenue"] = df["gross_revenue"].shift(1)
        df["mom_variance"] = df["gross_revenue"] - df["prev_revenue"]
        df["mom_pct"] = (
            df["mom_variance"] / df["prev_revenue"] * 100
        ).round(2)
        df["gp_margin_pct"] = (
            df["gross_profit"] / df["gross_revenue"] * 100
        ).round(2)
        df["revenue_target"] = TARGETS["revenue_targets"]["monthly"]
        df["vs_target"] = df["gross_revenue"] - df["revenue_target"]
        df["target_attainment_pct"] = (
            df["gross_revenue"] / df["revenue_target"] * 100
        ).round(2)
        return df

    def quarterly_revenue(self) -> pd.DataFrame:
        sql = """
        SELECT
            strftime('%Y', o.order_date)  AS year,
            'Q' || ((CAST(strftime('%m', o.order_date) AS INTEGER) - 1) / 3 + 1) AS quarter,
            ROUND(SUM(oi.line_revenue), 2) AS gross_revenue,
            ROUND(SUM(oi.line_revenue - oi.quantity * p.unit_cost), 2) AS gross_profit,
            COUNT(DISTINCT o.order_id)     AS total_orders
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.status = 'Completed'
        GROUP BY year, quarter
        ORDER BY year, quarter
        """
        df = self.db.query_df(sql)
        if not df.empty:
            df["gp_margin_pct"] = (df["gross_profit"] / df["gross_revenue"] * 100).round(2)
            df["q_target"] = TARGETS["revenue_targets"]["quarterly"]
        return df

    def revenue_summary(self) -> dict:
        sql_total = """
        SELECT
            ROUND(SUM(oi.line_revenue), 2)                               AS total_revenue,
            ROUND(SUM(oi.line_revenue - oi.quantity * p.unit_cost), 2)   AS total_profit,
            COUNT(DISTINCT o.order_id)                                    AS total_orders,
            ROUND(AVG(oi.line_revenue / CAST(oi.quantity AS REAL)), 2)   AS avg_order_value
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p     ON oi.product_id = p.product_id
        WHERE o.status = 'Completed'
        """
        row = self.db.query_df(sql_total).iloc[0]
        total_rev  = float(row["total_revenue"] or 0)
        total_prof = float(row["total_profit"]  or 0)
        return {
            "total_revenue":      total_rev,
            "total_profit":       total_prof,
            "total_orders":       int(row["total_orders"] or 0),
            "avg_order_value":    float(row["avg_order_value"] or 0),
            "gp_margin_pct":      round(total_prof / total_rev * 100, 2) if total_rev else 0,
            "revenue_target":     TARGETS["revenue_targets"]["annual"],
            "target_attainment":  round(total_rev / TARGETS["revenue_targets"]["annual"] * 100, 2),
        }

    # ──────────────────────────── ORDERS ─────────────────────────────────────

    def monthly_orders(self) -> pd.DataFrame:
        sql = """
        SELECT
            strftime('%Y-%m', o.order_date) AS period,
            COUNT(DISTINCT o.order_id)      AS total_orders,
            COUNT(CASE WHEN o.status='Completed' THEN 1 END) AS completed,
            COUNT(CASE WHEN o.status='Cancelled' THEN 1 END) AS cancelled,
            COUNT(CASE WHEN o.status='Returned'  THEN 1 END) AS returned,
            COUNT(CASE WHEN o.status='Pending'   THEN 1 END) AS pending,
            ROUND(COUNT(CASE WHEN o.status='Completed' THEN 1 END)*100.0
                  / COUNT(o.order_id), 2)   AS fulfillment_rate,
            ROUND(AVG(JULIANDAY(o.ship_date) - JULIANDAY(o.order_date)), 1) AS avg_ship_days
        FROM orders o
        GROUP BY period
        ORDER BY period
        """
        df = self.db.query_df(sql)
        if not df.empty:
            df["cancellation_rate"] = (
                df["cancelled"] / df["total_orders"] * 100
            ).round(2)
            df["return_rate"] = (
                df["returned"] / df["total_orders"] * 100
            ).round(2)
        return df

    def orders_by_region(self) -> pd.DataFrame:
        sql = """
        SELECT
            o.shipping_region,
            COUNT(DISTINCT o.order_id)      AS total_orders,
            ROUND(SUM(oi.line_revenue), 2)  AS total_revenue,
            ROUND(AVG(oi.line_revenue), 2)  AS avg_order_value
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        WHERE o.status = 'Completed'
        GROUP BY o.shipping_region
        ORDER BY total_revenue DESC
        """
        return self.db.query_df(sql)

    # ──────────────────────────── CATEGORIES ─────────────────────────────────

    def category_summary(self) -> pd.DataFrame:
        sql = """
        SELECT
            p.category,
            COUNT(DISTINCT oi.order_id)      AS total_orders,
            SUM(oi.quantity)                 AS units_sold,
            ROUND(SUM(oi.line_revenue), 2)   AS gross_revenue,
            ROUND(SUM(oi.line_revenue - oi.quantity * p.unit_cost), 2) AS gross_profit,
            ROUND(
                SUM(oi.line_revenue) * 100.0
                / SUM(SUM(oi.line_revenue)) OVER (), 2
            )                                AS revenue_share_pct,
            ROUND(
                SUM(oi.line_revenue - oi.quantity * p.unit_cost)
                / SUM(oi.line_revenue) * 100, 2
            )                                AS gp_margin_pct
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o   ON oi.order_id   = o.order_id
        WHERE o.status = 'Completed'
        GROUP BY p.category
        ORDER BY gross_revenue DESC
        """
        return self.db.query_df(sql)

    def monthly_category_trend(self) -> pd.DataFrame:
        sql = """
        SELECT
            strftime('%Y-%m', o.order_date) AS period,
            p.category,
            ROUND(SUM(oi.line_revenue), 2)  AS revenue,
            SUM(oi.quantity)                AS units_sold
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o   ON oi.order_id   = o.order_id
        WHERE o.status = 'Completed'
        GROUP BY period, p.category
        ORDER BY period, revenue DESC
        """
        return self.db.query_df(sql)

    def top_products(self, n: int = 10) -> pd.DataFrame:
        sql = f"""
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            SUM(oi.quantity)                AS units_sold,
            ROUND(SUM(oi.line_revenue), 2)  AS total_revenue,
            ROUND(
                SUM(oi.line_revenue) * 100.0
                / SUM(SUM(oi.line_revenue)) OVER (), 2
            )                               AS revenue_share_pct
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        JOIN orders o   ON oi.order_id   = o.order_id
        WHERE o.status = 'Completed'
        GROUP BY p.product_id
        ORDER BY total_revenue DESC
        LIMIT {n}
        """
        return self.db.query_df(sql)

    def return_rate_by_category(self) -> pd.DataFrame:
        sql = """
        SELECT
            p.category,
            COUNT(DISTINCT oi.order_id)  AS total_orders,
            COALESCE(SUM(r.quantity), 0) AS returned_units,
            ROUND(COALESCE(SUM(r.refund_amount), 0), 2) AS total_refunds,
            ROUND(
                COALESCE(COUNT(DISTINCT r.return_id), 0) * 100.0
                / COUNT(DISTINCT oi.order_id), 2
            )                            AS return_rate_pct
        FROM order_items oi
        JOIN products p  ON oi.product_id = p.product_id
        JOIN orders o    ON oi.order_id   = o.order_id
        LEFT JOIN returns r ON r.order_id = o.order_id AND r.product_id = oi.product_id
        WHERE o.status IN ('Completed','Returned')
        GROUP BY p.category
        ORDER BY return_rate_pct DESC
        """
        return self.db.query_df(sql)

    # ──────────────────────────── CUSTOMERS ──────────────────────────────────

    def top_customers(self, n: int = 15) -> pd.DataFrame:
        sql = f"""
        SELECT
            c.customer_id,
            c.full_name,
            c.segment,
            c.city || ', ' || c.state AS location,
            COUNT(DISTINCT o.order_id)           AS total_orders,
            ROUND(SUM(oi.line_revenue), 2)       AS lifetime_value,
            ROUND(AVG(oi.line_revenue), 2)       AS avg_order_value,
            MIN(o.order_date)                    AS first_order,
            MAX(o.order_date)                    AS last_order
        FROM customers c
        JOIN orders o      ON c.customer_id = o.customer_id
        JOIN order_items oi ON o.order_id   = oi.order_id
        WHERE o.status = 'Completed'
        GROUP BY c.customer_id
        ORDER BY lifetime_value DESC
        LIMIT {n}
        """
        return self.db.query_df(sql)

    def segment_summary(self) -> pd.DataFrame:
        sql = """
        SELECT
            c.segment,
            COUNT(DISTINCT c.customer_id)  AS customer_count,
            COUNT(DISTINCT o.order_id)     AS total_orders,
            ROUND(SUM(oi.line_revenue), 2) AS total_revenue,
            ROUND(AVG(oi.line_revenue), 2) AS avg_order_value,
            ROUND(
                SUM(oi.line_revenue) * 100.0
                / SUM(SUM(oi.line_revenue)) OVER (), 2
            )                              AS revenue_share_pct
        FROM customers c
        JOIN orders o      ON c.customer_id = o.customer_id
        JOIN order_items oi ON o.order_id   = oi.order_id
        WHERE o.status = 'Completed'
        GROUP BY c.segment
        ORDER BY total_revenue DESC
        """
        return self.db.query_df(sql)

    def new_vs_returning(self) -> pd.DataFrame:
        sql = """
        WITH first_orders AS (
            SELECT customer_id, MIN(order_date) AS first_date
            FROM orders WHERE status='Completed' GROUP BY customer_id
        )
        SELECT
            strftime('%Y-%m', o.order_date) AS period,
            ROUND(SUM(CASE WHEN o.order_date = fo.first_date
                 THEN oi.line_revenue ELSE 0 END), 2) AS new_revenue,
            ROUND(SUM(CASE WHEN o.order_date > fo.first_date
                 THEN oi.line_revenue ELSE 0 END), 2) AS returning_revenue,
            COUNT(DISTINCT CASE WHEN o.order_date = fo.first_date
                 THEN o.customer_id END)              AS new_customers,
            COUNT(DISTINCT CASE WHEN o.order_date > fo.first_date
                 THEN o.customer_id END)              AS returning_customers
        FROM orders o
        JOIN order_items oi ON o.order_id    = oi.order_id
        JOIN first_orders fo ON o.customer_id = fo.customer_id
        WHERE o.status = 'Completed'
        GROUP BY period ORDER BY period
        """
        return self.db.query_df(sql)

    # ──────────────────────────── FULL RUN ───────────────────────────────────

    def compute_all(self) -> dict:
        """Compute all KPIs and return a structured result dictionary."""
        print("[KPI] Computing KPIs...")
        results = {
            "summary":               self.revenue_summary(),
            "monthly_revenue":       self.monthly_revenue(),
            "quarterly_revenue":     self.quarterly_revenue(),
            "monthly_orders":        self.monthly_orders(),
            "orders_by_region":      self.orders_by_region(),
            "category_summary":      self.category_summary(),
            "monthly_category":      self.monthly_category_trend(),
            "top_products":          self.top_products(10),
            "category_returns":      self.return_rate_by_category(),
            "top_customers":         self.top_customers(15),
            "segment_summary":       self.segment_summary(),
            "new_vs_returning":      self.new_vs_returning(),
        }
        totals = results["summary"]
        print(f"  [OK] Total Revenue : ${totals['total_revenue']:>12,.2f}")
        print(f"  [OK] Total Orders  : {totals['total_orders']:>12,}")
        print(f"  [OK] Avg Order Val : ${totals['avg_order_value']:>12,.2f}")
        print(f"  [OK] GP Margin     : {totals['gp_margin_pct']:>11.1f}%")
        print("  [OK] All KPIs computed\n")
        return results
