-- ============================================================
-- E-Commerce Sales Analysis — Database Schema
-- Project: RetailCo Analytics
-- Version: 1.0.0
-- Description: Normalized schema for order, product, customer,
--              and return tracking.
-- ============================================================

PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- CUSTOMERS
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS customers (
    customer_id     TEXT PRIMARY KEY,
    full_name       TEXT NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    city            TEXT,
    state           TEXT,
    country         TEXT DEFAULT 'US',
    segment         TEXT CHECK(segment IN ('B2C', 'B2B', 'VIP')),
    registration_date DATE,
    is_active       INTEGER DEFAULT 1
);

-- ------------------------------------------------------------
-- PRODUCTS
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    product_id      TEXT PRIMARY KEY,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    sub_category    TEXT,
    unit_cost       REAL NOT NULL,
    unit_price      REAL NOT NULL,
    sku             TEXT UNIQUE,
    is_active       INTEGER DEFAULT 1
);

-- ------------------------------------------------------------
-- ORDERS
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    order_id        TEXT PRIMARY KEY,
    customer_id     TEXT NOT NULL REFERENCES customers(customer_id),
    order_date      DATE NOT NULL,
    ship_date       DATE,
    status          TEXT CHECK(status IN ('Completed','Pending','Cancelled','Returned')),
    payment_method  TEXT,
    shipping_region TEXT,
    discount_pct    REAL DEFAULT 0.0
);

-- ------------------------------------------------------------
-- ORDER LINE ITEMS
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
    item_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        TEXT NOT NULL REFERENCES orders(order_id),
    product_id      TEXT NOT NULL REFERENCES products(product_id),
    quantity        INTEGER NOT NULL,
    unit_price      REAL NOT NULL,
    discount_pct    REAL DEFAULT 0.0,
    line_revenue    REAL GENERATED ALWAYS AS
                        (quantity * unit_price * (1 - discount_pct)) STORED
);

-- ------------------------------------------------------------
-- RETURNS
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS returns (
    return_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        TEXT NOT NULL REFERENCES orders(order_id),
    product_id      TEXT NOT NULL REFERENCES products(product_id),
    return_date     DATE NOT NULL,
    quantity        INTEGER NOT NULL,
    reason          TEXT,
    refund_amount   REAL
);

-- ------------------------------------------------------------
-- INDEXES for query performance
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_orders_date     ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_items_order     ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_product   ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_products_cat    ON products(category);
CREATE INDEX IF NOT EXISTS idx_returns_order   ON returns(order_id);
