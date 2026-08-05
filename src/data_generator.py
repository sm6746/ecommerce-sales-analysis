"""
E-Commerce Sales Analysis
src/data_generator.py

Generates realistic synthetic e-commerce data and saves it to CSV files.
Uses Faker for realistic names/emails and numpy for statistical distributions.

Usage:
    python src/data_generator.py
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import date, timedelta
from faker import Faker
import yaml

fake = Faker("en_US")
random.seed(42)
np.random.seed(42)

# ─── Load Config ─────────────────────────────────────────────────────────────

with open("config/config.yaml") as f:
    cfg = yaml.safe_load(f)

CATEGORIES = cfg["categories"]
RAW_DIR    = cfg["paths"]["raw_data"]
os.makedirs(RAW_DIR, exist_ok=True)

# ─── Constants ────────────────────────────────────────────────────────────────

START_DATE = date(2024, 1, 1)
END_DATE   = date(2024, 12, 31)
N_CUSTOMERS = 800
N_PRODUCTS  = 120
N_ORDERS    = 4200

REGIONS = ["Northeast", "Southeast", "Midwest", "Southwest", "West", "International"]
PAYMENT_METHODS = ["Credit Card", "PayPal", "Debit Card", "Buy Now Pay Later", "Gift Card"]
SEGMENTS = ["B2C", "B2B", "VIP"]

CATEGORY_CONFIG = {
    "Electronics":       {"price_range": (50, 1200), "cost_mult": 0.55, "sub_cats": ["Laptops", "Phones", "Accessories", "Audio"]},
    "Apparel":           {"price_range": (15, 250),  "cost_mult": 0.35, "sub_cats": ["Men's", "Women's", "Kids", "Activewear"]},
    "Home & Kitchen":    {"price_range": (20, 500),  "cost_mult": 0.45, "sub_cats": ["Cookware", "Furniture", "Décor", "Bedding"]},
    "Sports & Outdoors": {"price_range": (25, 400),  "cost_mult": 0.50, "sub_cats": ["Fitness", "Camping", "Water Sports", "Team Sports"]},
    "Books & Media":     {"price_range": (8,  80),   "cost_mult": 0.25, "sub_cats": ["Fiction", "Non-Fiction", "Textbooks", "Digital"]},
}

def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


# ─── Customers ───────────────────────────────────────────────────────────────

def generate_customers(n: int) -> pd.DataFrame:
    records = []
    for i in range(n):
        seg_weights = [0.65, 0.25, 0.10]
        segment = random.choices(SEGMENTS, weights=seg_weights)[0]
        records.append({
            "customer_id":        f"CUST-{i+1:05d}",
            "full_name":          fake.name(),
            "email":              fake.unique.email(),
            "city":               fake.city(),
            "state":              fake.state_abbr(),
            "country":            "US",
            "segment":            segment,
            "registration_date":  random_date(date(2022, 1, 1), START_DATE).isoformat(),
            "is_active":          1,
        })
    return pd.DataFrame(records)


# ─── Products ────────────────────────────────────────────────────────────────

def generate_products(n: int) -> pd.DataFrame:
    records = []
    per_cat = n // len(CATEGORIES)
    i = 0
    for cat, cfg_cat in CATEGORY_CONFIG.items():
        sub_cats  = cfg_cat["sub_cats"]
        lo, hi    = cfg_cat["price_range"]
        cost_mult = cfg_cat["cost_mult"]
        for j in range(per_cat):
            price = round(random.uniform(lo, hi), 2)
            cost  = round(price * cost_mult * random.uniform(0.9, 1.1), 2)
            records.append({
                "product_id":   f"PROD-{i+1:04d}",
                "product_name": f"{random.choice(sub_cats)} {fake.word().capitalize()} {random.choice(['Pro','Plus','Elite','Standard','Basic'])}",
                "category":     cat,
                "sub_category": random.choice(sub_cats),
                "unit_cost":    cost,
                "unit_price":   price,
                "sku":          f"SKU-{fake.bothify('??##??##').upper()}",
                "is_active":    1,
            })
            i += 1
    return pd.DataFrame(records)


# ─── Orders & Order Items ─────────────────────────────────────────────────────

def generate_orders(n: int, customers: pd.DataFrame, products: pd.DataFrame):
    order_records = []
    item_records  = []

    cust_ids = customers["customer_id"].tolist()
    prod_df  = products.set_index("product_id")

    # Simulate seasonality: Q4 gets ~35% of orders
    monthly_weights = [0.06, 0.06, 0.07, 0.07, 0.08, 0.08,
                       0.08, 0.08, 0.09, 0.09, 0.12, 0.12]

    def pick_date():
        month = random.choices(range(1, 13), weights=monthly_weights)[0]
        year  = START_DATE.year
        start = date(year, month, 1)
        end   = date(year, month, 28)
        return random_date(start, end)

    statuses = ["Completed", "Completed", "Completed", "Completed",
                "Completed", "Cancelled", "Returned", "Pending"]

    for i in range(n):
        order_date = pick_date()
        status     = random.choice(statuses)
        ship_date  = (order_date + timedelta(days=random.randint(1, 7))) if status == "Completed" else None
        discount   = round(random.choices([0, 0.05, 0.10, 0.15, 0.20],
                                          weights=[50, 20, 15, 10, 5])[0], 2)
        order_id   = f"ORD-{i+1:06d}"

        order_records.append({
            "order_id":        order_id,
            "customer_id":     random.choice(cust_ids),
            "order_date":      order_date.isoformat(),
            "ship_date":       ship_date.isoformat() if ship_date else None,
            "status":          status,
            "payment_method":  random.choice(PAYMENT_METHODS),
            "shipping_region": random.choice(REGIONS),
            "discount_pct":    discount,
        })

        # 1–4 items per order
        n_items = random.choices([1, 2, 3, 4], weights=[50, 30, 15, 5])[0]
        selected_prods = products.sample(n_items)
        for _, prod in selected_prods.iterrows():
            qty = random.randint(1, 5)
            item_records.append({
                "order_id":    order_id,
                "product_id":  prod["product_id"],
                "quantity":    qty,
                "unit_price":  prod["unit_price"],
                "discount_pct": discount,
            })

    return pd.DataFrame(order_records), pd.DataFrame(item_records)


# ─── Returns ─────────────────────────────────────────────────────────────────

def generate_returns(orders: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    returned_orders = orders[orders["status"] == "Returned"]["order_id"].tolist()
    records = []
    for oid in returned_orders:
        matching = items[items["order_id"] == oid]
        if matching.empty:
            continue
        row = matching.sample(1).iloc[0]
        ret_date = pd.to_datetime(
            orders.loc[orders["order_id"] == oid, "order_date"].values[0]
        ) + pd.Timedelta(days=random.randint(3, 21))
        refund = round(row["unit_price"] * row["quantity"] * (1 - row["discount_pct"]), 2)
        records.append({
            "order_id":      oid,
            "product_id":    row["product_id"],
            "return_date":   ret_date.date().isoformat(),
            "quantity":      row["quantity"],
            "reason":        random.choice(["Defective", "Wrong item", "Changed mind", "Not as described", "Quality issue"]),
            "refund_amount": refund,
        })
    return pd.DataFrame(records)


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("[DATA] Generating synthetic e-commerce data...")

    customers = generate_customers(N_CUSTOMERS)
    print(f"  [OK] Customers : {len(customers):,}")
    customers.to_csv(f"{RAW_DIR}/customers.csv", index=False)

    products = generate_products(N_PRODUCTS)
    print(f"  [OK] Products  : {len(products):,}")
    products.to_csv(f"{RAW_DIR}/products.csv", index=False)

    orders, items = generate_orders(N_ORDERS, customers, products)
    print(f"  [OK] Orders    : {len(orders):,}")
    print(f"  [OK] Line Items: {len(items):,}")
    orders.to_csv(f"{RAW_DIR}/orders.csv", index=False)
    items.to_csv(f"{RAW_DIR}/order_items.csv", index=False)

    returns = generate_returns(orders, items)
    print(f"  [OK] Returns   : {len(returns):,}")
    returns.to_csv(f"{RAW_DIR}/returns.csv", index=False)

    print("\n[OK] Data generation complete. Files saved to:", RAW_DIR)


if __name__ == "__main__":
    main()
