"""
E-Commerce Sales Analysis
src/scheduler.py

Main entry point — orchestrates the full pipeline:
  1. Generate synthetic data (if not present)
  2. Initialize SQLite schema
  3. Ingest CSV data
  4. Compute all KPIs
  5. Build Excel report

Run manually:
    python src/scheduler.py

Or schedule via cron (daily at 6 AM):
    0 6 * * * cd /path/to/project && python src/scheduler.py >> logs/scheduler.log 2>&1
"""

import os
import sys
import time
from datetime import datetime

# ── Allow running from project root ───────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_generator import main as generate_data
from src.db_engine       import DBEngine, DataLoader
from src.kpi_calculator  import KPICalculator
from src.report_builder  import ReportBuilder

BANNER = r"""
╔══════════════════════════════════════════════════════════════╗
║      E-Commerce Sales Analysis — Automated Report Pipeline  ║
║      RetailCo Analytics  |  Version 1.0.0                   ║
╚══════════════════════════════════════════════════════════════╝
"""


def run_pipeline(force_regenerate: bool = False) -> str:
    """Execute the full ETL → KPI → Report pipeline."""
    start = time.time()
    print(BANNER)
    print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # ── Step 1: Generate data if needed ─────────────────────────────────────
    orders_csv = "data/raw/orders.csv"
    if force_regenerate or not os.path.exists(orders_csv):
        print("=" * 64)
        print("STEP 1 — Generating Synthetic Data")
        print("=" * 64)
        generate_data()
    else:
        print("STEP 1 — Raw data found, skipping generation ✔\n")

    # ── Step 2: Database setup ───────────────────────────────────────────────
    print("=" * 64)
    print("STEP 2 — Initializing Database")
    print("=" * 64)
    engine = DBEngine()
    engine.initialize_schema()

    # ── Step 3: Ingest CSVs ──────────────────────────────────────────────────
    print("\n" + "=" * 64)
    print("STEP 3 — Loading Data into SQLite")
    print("=" * 64)
    loader = DataLoader(engine)
    loader.ingest_all()

    # ── Step 4: KPI computation ──────────────────────────────────────────────
    print("=" * 64)
    print("STEP 4 — Computing KPIs")
    print("=" * 64)
    calc = KPICalculator(engine)
    kpis = calc.compute_all()

    # ── Step 5: Report generation ────────────────────────────────────────────
    print("=" * 64)
    print("STEP 5 — Building Excel Report")
    print("=" * 64)
    builder  = ReportBuilder(kpis)
    filename = builder.build()

    # ── Done ─────────────────────────────────────────────────────────────────
    elapsed = time.time() - start
    engine.close()
    print("\n" + "=" * 64)
    print(f"✅ Pipeline complete in {elapsed:.1f}s")
    print(f"📁 Report: {filename}")
    print("=" * 64)
    return filename


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="E-Commerce Sales Analysis — Report Pipeline"
    )
    parser.add_argument(
        "--regenerate", action="store_true",
        help="Force regeneration of synthetic data even if files exist"
    )
    args = parser.parse_args()
    run_pipeline(force_regenerate=args.regenerate)
