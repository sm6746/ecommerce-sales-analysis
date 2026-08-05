# KPI Definitions & Formulas
## E-Commerce Sales Analysis — RetailCo Analytics

> This document is the single source of truth for all KPI definitions.
> All SQL queries and report labels use these exact definitions.

---

## Revenue KPIs

| KPI | Definition | Formula | SQL Expression |
|-----|-----------|---------|----------------|
| **Gross Revenue** | Total value of all line items before order-level discount | `SUM(quantity × unit_price)` | `SUM(oi.line_revenue)` |
| **Net Revenue** | Gross Revenue after applying order-level discount | `Gross Revenue × (1 − discount_pct)` | `SUM(oi.line_revenue * (1 - o.discount_pct))` |
| **Gross Profit** | Net Revenue minus Cost of Goods Sold | `Net Revenue − (quantity × unit_cost)` | `SUM(oi.line_revenue - oi.quantity * p.unit_cost)` |
| **GP Margin %** | Gross Profit as a percentage of Gross Revenue | `(Gross Profit / Gross Revenue) × 100` | Computed in Python |
| **MoM Variance** | Absolute change in Gross Revenue vs prior month | `Current Month Revenue − Prior Month Revenue` | `LAG()` window function |
| **MoM % Change** | Percentage change in revenue vs prior month | `(MoM Variance / Prior Revenue) × 100` | Computed in Python |
| **Target Attainment %** | Actual revenue as % of configured target | `(Actual / Target) × 100` | Computed in Python |
| **Revenue Conceded** | Revenue foregone due to applied discounts | `SUM(quantity × unit_price × discount_pct)` | SQL aggregation |

---

## Orders KPIs

| KPI | Definition | Formula |
|-----|-----------|---------|
| **Total Orders** | Count of all order records regardless of status | `COUNT(DISTINCT order_id)` |
| **Completed Orders** | Orders with status = 'Completed' | `COUNT(CASE WHEN status='Completed')` |
| **Fulfillment Rate %** | % of orders successfully completed | `(Completed / Total) × 100` |
| **Cancellation Rate %** | % of orders cancelled before fulfillment | `(Cancelled / Total) × 100` |
| **Return Rate %** | % of completed orders subsequently returned | `(Returned / Total) × 100` |
| **Avg Order Value (AOV)** | Average revenue per completed order | `Gross Revenue / Completed Orders` |
| **Avg Ship Days** | Mean days between order_date and ship_date | `AVG(JULIANDAY(ship_date) - JULIANDAY(order_date))` |

---

## Category KPIs

| KPI | Definition |
|-----|-----------|
| **Revenue Share %** | Category's % of total gross revenue for the period |
| **Category GP Margin %** | Gross Profit as % of Gross Revenue, for category |
| **Units Sold** | Total quantity of items sold in category |
| **YoY Growth %** | `(Current Year Revenue − Prior Year Revenue) / Prior Year Revenue × 100` |
| **Category Return Rate %** | Returns in category / total orders in category × 100 |
| **Total Refunds** | Sum of `refund_amount` for all category returns |

---

## Customer KPIs

| KPI | Definition |
|-----|-----------|
| **Lifetime Value (LTV)** | Total gross revenue attributed to a customer across all completed orders |
| **Avg Order Value per Customer** | Customer's LTV / their total completed orders |
| **Repeat Rate %** | % of customers with more than 1 completed order |
| **Segment Revenue Share %** | Segment's % of total gross revenue |
| **New Customer Revenue** | Revenue from customers placing their first-ever order in the period |
| **Returning Customer Revenue** | Revenue from customers who previously ordered |
| **Customer Tenure (days)** | `JULIANDAY(last_order_date) - JULIANDAY(first_order_date)` |

---

## Status Definitions

| Order Status | Meaning | Included in Revenue KPIs? |
|-------------|---------|--------------------------|
| `Completed` | Order delivered and accepted | ✅ Yes |
| `Pending` | Order placed, not yet fulfilled | ❌ No |
| `Cancelled` | Order voided before shipment | ❌ No |
| `Returned` | Order delivered but returned | ❌ No (excluded from revenue) |

---

## Thresholds & Targets (configured in `config/config.yaml`)

| Metric | Default Target | Color Code in Report |
|--------|---------------|---------------------|
| Monthly Revenue | $150,000 | Green ≥ target, Red < target |
| Quarterly Revenue | $450,000 | Green ≥ target |
| Annual Revenue | $1,800,000 | Green ≥ target |
| Average Order Value | $120 | Green ≥ target |
| GP Margin % | ≥ 30% | Green ≥ 30%, Amber < 30% |
| Return Rate % | ≤ 8% | Green ≤ threshold, Red > threshold |
| Fulfillment Rate % | ≥ 80% | Green ≥ 80%, Red < 80% |

---

## Notes

- All revenue figures are in **USD**.
- Periods are reported as `YYYY-MM` (ISO format internally), displayed as `Mon YYYY` in reports.
- "Completed" is the only status contributing to revenue, profit, and order volume KPIs.
- Discount is applied at order level; all line items in a discounted order share the same discount %.
