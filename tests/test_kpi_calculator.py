"""
tests/test_kpi_calculator.py

Unit tests for KPI calculation logic.
Run with: python -m pytest tests/ -v
"""

import os
import sys
import sqlite3
import pytest
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.db_engine      import DBEngine
from src.kpi_calculator import KPICalculator


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    """Create an in-memory test database with minimal seed data."""
    tmp = tmp_path_factory.mktemp("db")
    db_path = str(tmp / "test.db")
    eng = DBEngine(db_path=db_path)
    eng.initialize_schema()

    conn = eng.conn
    conn.executescript("""
        INSERT INTO customers VALUES
            ('C001','Alice Smith','alice@test.com','Austin','TX','US','B2C','2023-01-01',1),
            ('C002','Bob Jones','bob@test.com','Denver','CO','US','VIP','2023-02-01',1);

        INSERT INTO products VALUES
            ('P001','Laptop Pro','Electronics','Laptops',400.0,800.0,'SKU-001',1),
            ('P002','Running Shoe','Sports & Outdoors','Fitness',30.0,90.0,'SKU-002',1);

        INSERT INTO orders VALUES
            ('ORD-001','C001','2024-01-15','2024-01-17','Completed','Credit Card','Northeast',0.0),
            ('ORD-002','C001','2024-02-10','2024-02-12','Completed','PayPal','Northeast',0.05),
            ('ORD-003','C002','2024-01-20','2024-01-22','Completed','Credit Card','West',0.0),
            ('ORD-004','C002','2024-03-05',NULL,'Cancelled','Debit Card','West',0.0),
            ('ORD-005','C001','2024-01-25','2024-01-27','Returned','Credit Card','Northeast',0.0);

        INSERT INTO order_items(order_id,product_id,quantity,unit_price,discount_pct) VALUES
            ('ORD-001','P001',1,800.0,0.0),
            ('ORD-001','P002',2,90.0,0.0),
            ('ORD-002','P002',1,90.0,0.05),
            ('ORD-003','P001',1,800.0,0.0),
            ('ORD-004','P002',3,90.0,0.0),
            ('ORD-005','P002',1,90.0,0.0);

        INSERT INTO returns(order_id,product_id,return_date,quantity,reason,refund_amount) VALUES
            ('ORD-005','P002','2024-02-05',1,'Changed mind',90.0);
    """)
    conn.commit()
    yield eng
    eng.close()


@pytest.fixture(scope="module")
def calc(engine):
    return KPICalculator(engine)


# ─── Revenue Tests ────────────────────────────────────────────────────────────

class TestRevenueKPIs:

    def test_monthly_revenue_returns_dataframe(self, calc):
        df = calc.monthly_revenue()
        assert isinstance(df, pd.DataFrame)
        assert not df.empty

    def test_monthly_revenue_columns(self, calc):
        df = calc.monthly_revenue()
        expected = ["period", "gross_revenue", "net_revenue", "gross_profit"]
        for col in expected:
            assert col in df.columns, f"Missing column: {col}"

    def test_january_revenue_correct(self, calc):
        df = calc.monthly_revenue()
        jan = df[df["period"] == "2024-01"]
        assert not jan.empty, "January data missing"
        # ORD-001: 800 + 180 = 980; ORD-003: 800 → total = 1780
        assert float(jan["gross_revenue"].iloc[0]) == pytest.approx(1780.0, rel=1e-2)

    def test_revenue_summary_keys(self, calc):
        s = calc.revenue_summary()
        for key in ["total_revenue", "total_profit", "total_orders",
                    "avg_order_value", "gp_margin_pct"]:
            assert key in s, f"Missing key: {key}"

    def test_revenue_summary_positive(self, calc):
        s = calc.revenue_summary()
        assert s["total_revenue"] > 0
        assert s["total_orders"] > 0
        assert 0 <= s["gp_margin_pct"] <= 100

    def test_quarterly_revenue_shape(self, calc):
        df = calc.quarterly_revenue()
        assert isinstance(df, pd.DataFrame)

    def test_mom_variance_calculation(self, calc):
        df = calc.monthly_revenue()
        # First row should have NaN mom_variance
        assert pd.isna(df["mom_variance"].iloc[0])
        # Second+ rows should have numeric variance
        if len(df) > 1:
            assert pd.notna(df["mom_variance"].iloc[1])


# ─── Orders Tests ─────────────────────────────────────────────────────────────

class TestOrderKPIs:

    def test_monthly_orders_returns_dataframe(self, calc):
        df = calc.monthly_orders()
        assert isinstance(df, pd.DataFrame)
        assert not df.empty

    def test_fulfillment_rate_range(self, calc):
        df = calc.monthly_orders()
        assert "fulfillment_rate" in df.columns
        for val in df["fulfillment_rate"].dropna():
            assert 0 <= float(val) <= 100

    def test_cancellation_and_return_rates_non_negative(self, calc):
        df = calc.monthly_orders()
        assert (df["cancellation_rate"] >= 0).all()
        assert (df["return_rate"] >= 0).all()

    def test_orders_by_region_returns_data(self, calc):
        df = calc.orders_by_region()
        assert isinstance(df, pd.DataFrame)
        if not df.empty:
            assert "shipping_region" in df.columns
            assert "total_revenue" in df.columns


# ─── Category Tests ───────────────────────────────────────────────────────────

class TestCategoryKPIs:

    def test_category_summary_returns_dataframe(self, calc):
        df = calc.category_summary()
        assert isinstance(df, pd.DataFrame)
        assert not df.empty

    def test_revenue_share_sums_to_100(self, calc):
        df = calc.category_summary()
        if not df.empty:
            total = df["revenue_share_pct"].sum()
            assert total == pytest.approx(100.0, rel=0.01)

    def test_gp_margin_between_0_and_100(self, calc):
        df = calc.category_summary()
        for val in df["gp_margin_pct"].dropna():
            assert 0 <= float(val) <= 100

    def test_top_products_limit(self, calc):
        df = calc.top_products(5)
        assert len(df) <= 5

    def test_top_products_sorted_by_revenue(self, calc):
        df = calc.top_products(10)
        if len(df) > 1:
            revenues = df["total_revenue"].tolist()
            assert revenues == sorted(revenues, reverse=True)

    def test_category_returns_dataframe(self, calc):
        df = calc.return_rate_by_category()
        assert isinstance(df, pd.DataFrame)


# ─── Customer Tests ───────────────────────────────────────────────────────────

class TestCustomerKPIs:

    def test_top_customers_limit(self, calc):
        df = calc.top_customers(10)
        assert len(df) <= 10

    def test_top_customers_sorted(self, calc):
        df = calc.top_customers(10)
        if len(df) > 1:
            vals = df["lifetime_value"].tolist()
            assert vals == sorted(vals, reverse=True)

    def test_segment_summary_returns_dataframe(self, calc):
        df = calc.segment_summary()
        assert isinstance(df, pd.DataFrame)

    def test_segment_revenue_share_sums_to_100(self, calc):
        df = calc.segment_summary()
        if not df.empty:
            total = df["revenue_share_pct"].sum()
            assert total == pytest.approx(100.0, rel=0.01)

    def test_new_vs_returning_returns_dataframe(self, calc):
        df = calc.new_vs_returning()
        assert isinstance(df, pd.DataFrame)

    def test_new_vs_returning_revenue_non_negative(self, calc):
        df = calc.new_vs_returning()
        if not df.empty:
            assert (df["new_revenue"] >= 0).all()
            assert (df["returning_revenue"] >= 0).all()


# ─── Integration Test ─────────────────────────────────────────────────────────

class TestComputeAll:

    def test_compute_all_returns_dict(self, calc):
        result = calc.compute_all()
        assert isinstance(result, dict)

    def test_compute_all_has_required_keys(self, calc):
        result = calc.compute_all()
        required = [
            "summary", "monthly_revenue", "quarterly_revenue",
            "monthly_orders", "orders_by_region", "category_summary",
            "monthly_category", "top_products", "category_returns",
            "top_customers", "segment_summary", "new_vs_returning"
        ]
        for key in required:
            assert key in result, f"Missing KPI key: {key}"

    def test_compute_all_summary_is_dict(self, calc):
        result = calc.compute_all()
        assert isinstance(result["summary"], dict)

    def test_compute_all_dataframes_are_dataframes(self, calc):
        result = calc.compute_all()
        df_keys = [k for k in result if k != "summary"]
        for key in df_keys:
            assert isinstance(result[key], pd.DataFrame), \
                f"Expected DataFrame for key: {key}"
