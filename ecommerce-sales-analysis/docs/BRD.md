# Business Requirements Document
## E-Commerce Sales Analysis — Process Documentation & Reporting

| | |
|---|---|
| **Document ID** | BRD-ECOM-2024-001 |
| **Version** | 1.0.0 |
| **Status** | Approved |
| **Date** | August 2024 |
| **Owner** | Analytics Team |
| **Stakeholders** | CFO, VP Sales, Head of Ops, Category Managers |

---

## 1. Executive Summary

RetailCo International requires an automated, recurring reporting system to track key e-commerce sales performance indicators. Currently, reporting is performed manually using ad-hoc Excel workbooks, leading to inconsistencies, version control issues, and significant analyst time overhead.

This project delivers an **end-to-end automated pipeline** that:
- Extracts transactional data from the sales database
- Computes standardized, reproducible KPIs
- Outputs professionally formatted Excel reports in Financial Statement style
- Can be scheduled for recurring delivery (weekly/monthly)

---

## 2. Business Context & Problem Statement

### 2.1 Current State
- Reports are produced manually, taking 4–6 hours per analyst per month
- KPI definitions vary between teams, causing conflicting numbers in meetings
- No centralized source of truth for revenue, orders, or category performance
- Non-technical stakeholders struggle to interpret raw data exports

### 2.2 Desired State
- Automated pipeline runs on schedule with zero analyst intervention
- All KPIs computed from a single, validated SQL layer
- Reports delivered in a familiar Excel format, styled for executive consumption
- FS-style layout (like a P&L) for revenue and profit presentation

---

## 3. Scope

### 3.1 In Scope
- Revenue analysis: gross, net, gross profit, MoM variance, target attainment
- Order analysis: volume, fulfillment rate, cancellation, return rate, AOV
- Category performance: revenue share, margin, YoY growth, return rate
- Customer insights: LTV, segment breakdown, new vs returning
- SQLite as the analytical database layer
- Excel as the primary report output format
- Scheduled automation via Python `scheduler.py`

### 3.2 Out of Scope
- Real-time dashboards or web front-ends
- Integration with live production databases (future phase)
- Marketing attribution or acquisition channel analysis
- Inventory and supply chain analysis

---

## 4. Stakeholder Requirements

| Stakeholder | Requirement |
|-------------|-------------|
| CFO | P&L summary with revenue vs target, GP margin |
| VP Sales | MoM revenue trend, regional performance |
| Head of Operations | Fulfillment rate, ship time, return rate by category |
| Category Managers | Category-level revenue, margin, top products |
| BI / Analytics | Reproducible SQL queries, documented KPI definitions |

---

## 5. Functional Requirements

### FR-001: Data Ingestion
- The system shall ingest order, product, customer, and returns data from CSV files
- All data shall be validated against the schema before loading
- Data must be idempotent — re-runs should not duplicate records

### FR-002: KPI Computation
- The system shall compute the following KPIs for each reporting period:
  - **Revenue**: Gross Revenue, Net Revenue, Gross Profit, GP Margin %
  - **Orders**: Total Orders, Completed, Cancelled, Returned, Fulfillment Rate %, AOV
  - **Categories**: Revenue Share %, GP Margin %, Return Rate %, YoY Growth
  - **Customers**: Lifetime Value, Segment Revenue Share, New vs Returning, Repeat Rate
- All KPI calculations shall be defined in SQL and documented in `docs/KPI_Definitions.md`

### FR-003: Report Output
- The report shall be produced as an `.xlsx` file
- The workbook shall contain 5 sheets: Executive Summary, Revenue, Orders, Categories, Customer Insights
- Formatting shall follow a professional Financial Statement style (navy/white palette, consistent column alignment)
- Reports shall be saved with a date-stamped filename: `ecommerce_report_YYYYMMDD.xlsx`

### FR-004: Automation
- The pipeline shall be executable from a single CLI command: `python src/scheduler.py`
- The pipeline shall support `--regenerate` flag for forced data refresh
- The system shall print a structured run log to stdout

### FR-005: Configuration
- All environment-specific settings (paths, targets, thresholds) shall reside in `config/config.yaml`
- No hardcoded business values shall appear in Python or SQL code

---

## 6. Non-Functional Requirements

| ID | Requirement | Target |
|----|------------|--------|
| NFR-001 | Pipeline runtime | < 60 seconds end-to-end |
| NFR-002 | Report correctness | KPI values match SQL query output |
| NFR-003 | Test coverage | ≥ 80% of KPI functions covered by automated tests |
| NFR-004 | Maintainability | All SQL queries in separate `.sql` files; no SQL in Python |
| NFR-005 | Accessibility | Report readable by non-technical stakeholders without Excel expertise |

---

## 7. Data Dictionary

| Table | Description | Key Columns |
|-------|-------------|-------------|
| `customers` | Registered customer profiles | customer_id, segment, registration_date |
| `products` | Product catalog | product_id, category, unit_cost, unit_price |
| `orders` | Order header records | order_id, customer_id, order_date, status, discount_pct |
| `order_items` | Line items per order | order_id, product_id, quantity, unit_price, line_revenue |
| `returns` | Return and refund records | return_id, order_id, product_id, refund_amount |

---

## 8. Assumptions

1. Data is available in CSV format in the `data/raw/` directory before pipeline run
2. A single fiscal year (calendar year) is the primary reporting period
3. "Completed" order status is the only status included in revenue KPIs
4. Gross Profit = Line Revenue − (Quantity × Unit Cost)
5. Discount is applied at the order level and cascades to all line items

---

## 9. Acceptance Criteria

| ID | Criterion | Verification |
|----|-----------|-------------|
| AC-001 | Pipeline completes without errors | Run `python src/scheduler.py` |
| AC-002 | Excel report has 5 sheets | Open output file in Excel |
| AC-003 | Revenue totals match SQL query | Cross-check sheet 2 vs `kpi_revenue.sql` |
| AC-004 | All tests pass | `pytest tests/ -v` shows 0 failures |
| AC-005 | Report file is date-stamped | Check `data/reports/` directory |

---

## 10. Sign-Off

| Role | Name | Date |
|------|------|------|
| Analytics Lead | — | — |
| CFO | — | — |
| VP Sales | — | — |
| Head of Operations | — | — |
