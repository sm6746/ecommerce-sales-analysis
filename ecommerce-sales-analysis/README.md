# E-Commerce Sales Analysis
## Process Documentation & Reporting
> **Python · SQL · Excel**  |  RetailCo Analytics  |  Version 1.0.0

---

## Overview

A **professional, automated E-Commerce sales analysis pipeline** that:
- Generates and ingests structured order/product/customer data into SQLite
- Runs modular SQL KPI queries (revenue, orders, categories, customers)
- Produces a **multi-sheet, FS-style Excel report** accessible to non-technical stakeholders
- Can be scheduled for recurring automated reporting

---

## Project Structure

```
ecommerce-sales-analysis/
├── config/
│   └── config.yaml              # All configurable settings
├── data/
│   ├── raw/                     # Generated CSV files (auto-created)
│   ├── processed/               # Reserved for future ETL outputs
│   └── reports/                 # Excel reports output here
├── sql/
│   ├── schema.sql               # Full normalized database schema
│   ├── kpi_revenue.sql          # Revenue KPI queries
│   ├── kpi_orders.sql           # Orders KPI queries
│   ├── kpi_category.sql         # Category performance queries
│   └── kpi_customers.sql        # Customer metrics queries
├── src/
│   ├── data_generator.py        # Synthetic data generator (Faker + numpy)
│   ├── db_engine.py             # SQLite engine + CSV ingestor
│   ├── kpi_calculator.py        # KPI computation engine
│   ├── report_builder.py        # Excel report builder (openpyxl)
│   └── scheduler.py             # Full pipeline entry point
├── tests/
│   └── test_kpi_calculator.py   # 25+ unit tests
└── docs/
    ├── BRD.md                   # Business Requirements Document
    ├── KPI_Definitions.md       # KPI glossary and formulas
    └── Process_Flow.md          # End-to-end process narrative
```

---

## Quick Start

### 1. Install dependencies
```bash
cd ecommerce-sales-analysis
pip install -r requirements.txt
```

### 2. Run the full pipeline
```bash
python src/scheduler.py
```

This will:
1. Generate ~4,200 realistic orders with customers, products, and returns
2. Initialize the SQLite database and load all data
3. Compute all KPIs (revenue, orders, categories, customers)
4. Output a professional Excel report to `data/reports/`

### 3. Force data regeneration
```bash
python src/scheduler.py --regenerate
```

### 4. Run tests
```bash
python -m pytest tests/ -v
```

---

## KPI Coverage

| Domain | KPIs |
|--------|------|
| **Revenue** | Gross Revenue, Net Revenue, Gross Profit, GP Margin %, MoM Variance, Target Attainment |
| **Orders** | Order Volume, Fulfillment Rate, Cancellation Rate, Return Rate, Avg Ship Days |
| **Categories** | Revenue Share, GP Margin, Units Sold, YoY Growth, Return Rate |
| **Customers** | Lifetime Value, Segment Split, New vs Returning, Repeat Rate |

---

## Excel Report Sheets

| Sheet | Contents |
|-------|----------|
| **Executive Summary** | KPI scorecard cards + FS-style P&L + Quarterly breakdown |
| **Revenue Report** | MoM revenue table with variance, % change, target vs actual |
| **Orders Report** | Monthly order volume, fulfillment %, regional breakdown |
| **Category Performance** | Revenue rank, margin, return rate, top 10 products |
| **Customer Insights** | Segment revenue, new vs returning, top 15 by LTV |

---

## Configuration (`config/config.yaml`)

| Setting | Description |
|---------|-------------|
| `database.path` | SQLite database file path |
| `reporting.company_name` | Appears in report headers |
| `kpis.revenue_targets` | Monthly / quarterly / annual revenue targets |
| `kpis.aov_target` | Average order value target |
| `kpis.return_rate_threshold` | Max acceptable return rate (flags red in report) |
| `categories` | Product category list |

---

## Scheduling (Cron)

```bash
# Run every Monday at 6:00 AM
0 6 * * 1 cd /path/to/ecommerce-sales-analysis && python src/scheduler.py >> logs/weekly.log 2>&1
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.10+ |
| Database | SQLite (via `sqlite3` + `pandas`) |
| Data Generation | `Faker`, `numpy` |
| Report Output | `openpyxl` |
| Testing | `pytest` |
| Config | `PyYAML` |

---

## Documents

- 📋 [Business Requirements Document](docs/BRD.md)
- 📐 [KPI Definitions & Formulas](docs/KPI_Definitions.md)
- 🔄 [Process Flow Documentation](docs/Process_Flow.md)
