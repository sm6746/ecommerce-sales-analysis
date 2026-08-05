"""
E-Commerce Sales Analysis
src/db_engine.py

SQLite database engine wrapper.
- Creates and manages the database connection
- Initializes schema from schema.sql
- Ingests CSV data into tables
- Provides a query runner that returns DataFrames
"""

import os
import sqlite3
import pandas as pd
import yaml
from pathlib import Path


# ─── Config ──────────────────────────────────────────────────────────────────

with open("config/config.yaml") as f:
    cfg = yaml.safe_load(f)

DB_PATH     = cfg["database"]["path"]
RAW_DIR     = cfg["paths"]["raw_data"]
SCHEMA_FILE = "sql/schema.sql"


# ─── Database Engine ─────────────────────────────────────────────────────────

class DBEngine:
    """Lightweight SQLite engine with DataFrame integration."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA foreign_keys=ON;")

    def initialize_schema(self) -> None:
        """Execute schema.sql to create all tables and indexes."""
        with open(SCHEMA_FILE, "r") as f:
            ddl = f.read()
        self.conn.executescript(ddl)
        self.conn.commit()
        print("  ✔ Schema initialized")

    def table_exists(self, table: str) -> bool:
        cur = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
        )
        return cur.fetchone() is not None

    def load_csv(self, table: str, csv_path: str, if_exists: str = "replace") -> int:
        """Load a CSV file into the specified table."""
        df = pd.read_csv(csv_path, low_memory=False)
        df.to_sql(table, self.conn, if_exists=if_exists, index=False)
        count = self.query_scalar(f"SELECT COUNT(*) FROM {table}")
        print(f"  ✔ Loaded {count:>6,} rows → {table}")
        return count

    def query_df(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        """Execute a SELECT query and return results as a DataFrame."""
        return pd.read_sql_query(sql, self.conn, params=params)

    def query_scalar(self, sql: str, params: tuple = ()):
        """Execute a query and return a single scalar value."""
        cur = self.conn.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None

    def execute(self, sql: str, params: tuple = ()) -> None:
        """Execute a non-SELECT statement."""
        self.conn.execute(sql, params)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# ─── Data Loader ─────────────────────────────────────────────────────────────

class DataLoader:
    """Ingests raw CSV data into the SQLite database."""

    CSV_MAP = {
        "customers":   "customers.csv",
        "products":    "products.csv",
        "orders":      "orders.csv",
        "order_items": "order_items.csv",
        "returns":     "returns.csv",
    }

    def __init__(self, engine: DBEngine, raw_dir: str = RAW_DIR):
        self.engine  = engine
        self.raw_dir = raw_dir

    def validate_files(self) -> bool:
        missing = []
        for fname in self.CSV_MAP.values():
            path = os.path.join(self.raw_dir, fname)
            if not os.path.exists(path):
                missing.append(path)
        if missing:
            print("❌ Missing raw data files:")
            for m in missing:
                print(f"   {m}")
            return False
        return True

    def ingest_all(self) -> None:
        """Load all CSV files into database tables."""
        if not self.validate_files():
            raise FileNotFoundError("Raw data files missing. Run data_generator.py first.")
        for table, fname in self.CSV_MAP.items():
            path = os.path.join(self.raw_dir, fname)
            self.engine.load_csv(table, path)
        print("\n✅ All data loaded into database:", self.engine.db_path)


# ─── Convenience ─────────────────────────────────────────────────────────────

def get_engine() -> DBEngine:
    """Return a configured DBEngine instance."""
    return DBEngine(DB_PATH)
