import os
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

from src.db_engine import DBEngine
from src.kpi_calculator import KPICalculator


@st.cache_data(show_spinner=False)
def load_kpis() -> dict:
    engine = DBEngine()
    calc = KPICalculator(engine)
    kpis = calc.compute_all()
    engine.close()
    return kpis


st.set_page_config(page_title="RetailCo Analytics", layout="wide")
st.title("RetailCo Analytics - Live Streamlit Dashboard")
st.caption("Live KPI dashboard driven by the existing SQLite database and KPI calculator.")

kpis = load_kpis()

summary = kpis["summary"]
monthly_revenue = kpis["monthly_revenue"]
monthly_orders = kpis["monthly_orders"]
category_summary = kpis["category_summary"]
top_products = kpis["top_products"]
top_customers = kpis["top_customers"]
segment_summary = kpis["segment_summary"]
new_vs_returning = kpis["new_vs_returning"]
orders_by_region = kpis["orders_by_region"]
category_returns = kpis["category_returns"]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"${summary['total_revenue']:,.0f}")
col2.metric("Total Orders", f"{summary['total_orders']:,}")
col3.metric("Avg Order Value", f"${summary['avg_order_value']:,.0f}")
col4.metric("GP Margin", f"{summary['gp_margin_pct']:.1f}%")

with st.expander("Summary details"):
    st.json(summary)

revenue_tab, orders_tab, category_tab, customer_tab = st.tabs([
    "Revenue",
    "Orders",
    "Categories",
    "Customers",
])

with revenue_tab:
    st.subheader("Monthly Revenue Trend")
    revenue_chart = monthly_revenue.set_index("period")
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(revenue_chart.index, revenue_chart["gross_revenue"], marker="o", linewidth=2, label="Gross Revenue")
    ax.set_title("Monthly Revenue")
    ax.set_xlabel("Period")
    ax.set_ylabel("Revenue")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    plt.tight_layout()
    st.pyplot(fig)

    st.subheader("Monthly Revenue Table")
    st.dataframe(monthly_revenue, use_container_width=True)

with orders_tab:
    st.subheader("Monthly Orders and Fulfillment")
    orders_chart = monthly_orders.set_index("period")
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(orders_chart.index, orders_chart["total_orders"], marker="o", linewidth=2, label="Total Orders")
    ax2 = ax.twinx()
    ax2.plot(orders_chart.index, orders_chart["completed"], marker="s", linewidth=2, color="green", label="Completed")
    ax.set_title("Monthly Orders and Completed Orders")
    ax.set_xlabel("Period")
    ax.set_ylabel("Orders")
    ax2.set_ylabel("Completed Orders")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(loc="upper left")
    ax2.legend(loc="upper right")
    plt.tight_layout()
    st.pyplot(fig)

    st.subheader("Orders by Region")
    st.dataframe(orders_by_region, use_container_width=True)

with category_tab:
    st.subheader("Category Revenue Summary")
    st.dataframe(category_summary, use_container_width=True)

    st.subheader("Top Products")
    st.dataframe(top_products, use_container_width=True)

    st.subheader("Return Rate by Category")
    st.dataframe(category_returns, use_container_width=True)

with customer_tab:
    st.subheader("Top Customers")
    st.dataframe(top_customers, use_container_width=True)

    st.subheader("Segment Summary")
    st.dataframe(segment_summary, use_container_width=True)

    st.subheader("New vs Returning Revenue")
    st.dataframe(new_vs_returning, use_container_width=True)
