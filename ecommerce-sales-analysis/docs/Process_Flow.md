# Process Flow Documentation
## E-Commerce Sales Analysis Pipeline

---

## End-to-End Process Overview

```
┌────────────────────────────────────────────────────────────────────┐
│              E-Commerce Sales Analysis Pipeline                     │
│                                                                    │
│  [Raw CSVs] ──► [SQLite DB] ──► [KPI Engine] ──► [Excel Report]   │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

---

## Process Steps

### Step 1 — Requirements Gathering

**Owner:** Analytics Lead  
**Inputs:** Stakeholder interviews, existing ad-hoc reports  
**Outputs:** BRD.md, KPI_Definitions.md

Activities:
1. Meet with CFO, VP Sales, Head of Ops, Category Managers
2. Document recurring reporting cadence (weekly, monthly)
3. Agree on KPI definitions (see `docs/KPI_Definitions.md`)
4. Define report layout and stakeholder-specific views
5. Sign off Business Requirements Document

---

### Step 2 — Data Modelling & Schema Design

**Owner:** Analytics Engineer  
**Files:** `sql/schema.sql`

Activities:
1. Design normalized schema: customers, products, orders, order_items, returns
2. Define foreign key constraints and indexes
3. Document data dictionary in BRD Section 7

Schema:
```
customers ──< orders ──< order_items >── products
                  └──────────────────────────────> returns
```

---

### Step 3 — Data Ingestion

**Owner:** Data Pipeline (`src/db_engine.py`)  
**Trigger:** Pipeline run via `scheduler.py`

1. Validate CSV files exist in `data/raw/`
2. Initialize SQLite schema (idempotent: `CREATE TABLE IF NOT EXISTS`)
3. Load each CSV into corresponding table (replace mode)
4. Log row counts for audit

```
data/raw/customers.csv    → customers    table
data/raw/products.csv     → products     table
data/raw/orders.csv       → orders       table
data/raw/order_items.csv  → order_items  table
data/raw/returns.csv      → returns      table
```

---

### Step 4 — KPI Computation

**Owner:** KPI Engine (`src/kpi_calculator.py`)  
**Inputs:** SQLite database  
**Outputs:** Dictionary of 12 DataFrames

All KPIs are computed via SQL queries. Python performs only:
- MoM variance / percentage change (window calculations easier in pandas)
- Target comparison (target values from config, not hardcoded in SQL)
- GP Margin % (derived from two SQL columns)

KPI modules:

| Module | Queries |
|--------|---------|
| Revenue | `monthly_revenue()`, `quarterly_revenue()`, `revenue_summary()` |
| Orders | `monthly_orders()`, `orders_by_region()` |
| Categories | `category_summary()`, `monthly_category_trend()`, `top_products()`, `return_rate_by_category()` |
| Customers | `top_customers()`, `segment_summary()`, `new_vs_returning()` |

---

### Step 5 — Report Generation

**Owner:** Report Builder (`src/report_builder.py`)  
**Inputs:** KPI dict  
**Outputs:** `data/reports/ecommerce_report_YYYYMMDD.xlsx`

Each sheet is built independently:

```
_build_executive_summary()   → "Executive Summary" sheet
_build_revenue_report()      → "Revenue Report" sheet
_build_orders_report()       → "Orders Report" sheet
_build_category_report()     → "Category Performance" sheet
_build_customer_insights()   → "Customer Insights" sheet
```

Report Formatting Standards:
- **Color Palette**: Navy (#1A2B5E), Blue (#2E4A9E), Light Gray (#F2F4F8)
- **Typography**: Calibri, 10pt body, 18pt sheet title, 9pt labels
- **Positive variances**: Green (#1A7A4A)
- **Negative variances**: Red (#C0392B)
- **At-risk / warning**: Amber (#D4880A)
- **Alternating row shading** for readability
- **Totals row**: Navy background with white text

---

### Step 6 — Scheduling & Automation

**Owner:** Operations / Analytics Lead  
**File:** `src/scheduler.py`

Manual run:
```bash
python src/scheduler.py
```

Scheduled (monthly, 1st of month at 7 AM):
```bash
0 7 1 * * cd /opt/ecommerce-analysis && python src/scheduler.py >> logs/monthly.log 2>&1
```

---

### Step 7 — Quality Assurance

**Owner:** Analytics Engineer  
**File:** `tests/test_kpi_calculator.py`

Test coverage:
- Revenue KPI correctness (known seed data assertions)
- MoM variance calculation
- Category revenue share sums to 100%
- Top customers sorted descending by LTV
- All compute_all() keys present and typed correctly

```bash
python -m pytest tests/ -v --tb=short
```

---

## Data Flow Diagram

```
[Faker / numpy]
     │
     ▼
[data/raw/*.csv]
     │
     ▼
[DBEngine.load_csv()]
     │
     ▼
[ecommerce.db (SQLite)]
     │
     ▼
[KPICalculator.compute_all()]
     │
     ├──► monthly_revenue
     ├──► quarterly_revenue
     ├──► monthly_orders
     ├──► category_summary
     ├──► top_products
     ├──► top_customers
     └──► ... (12 total)
     │
     ▼
[ReportBuilder.build()]
     │
     ▼
[data/reports/ecommerce_report_YYYYMMDD.xlsx]
     │
     ▼
[Stakeholder Distribution]
```

---

## Recurring Reporting Cadence

| Frequency | Scope | Recipients |
|-----------|-------|-----------|
| **Monthly** | Full pipeline run with all 5 sheets | CFO, VP Sales, Category Managers |
| **Quarterly** | Revenue + Category deep-dive | CFO, Board |
| **Weekly** | Orders + Fulfillment only (future) | Head of Operations |

---

## Change Management

To update KPI definitions:
1. Update `docs/KPI_Definitions.md`
2. Update the corresponding SQL in `sql/kpi_*.sql`
3. Update `src/kpi_calculator.py` if Python-layer change needed
4. Update unit test in `tests/test_kpi_calculator.py`
5. Re-run pipeline and validate report output
