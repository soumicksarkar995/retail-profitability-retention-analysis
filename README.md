# Retail Profitability & Customer Retention Analysis

**Portfolio case study for Data Analyst roles** · **Synthetic demo data** · **Python · SQL · Excel · Power BI**

> This project uses fully fictional, deterministic records. The results illustrate an analysis workflow; they are not claims about a real company, customers, or market.

## Executive summary

This case study examines a fictional omnichannel retailer over **2024-01-01 to 2025-12-31**. It focuses on the decisions an analyst can support with transaction-level data: where sales convert to contribution profit, how discount depth relates to margin, which categories lead on revenue and profit, and how repeat purchasing changes by acquisition cohort.

| KPI | Synthetic result |
|---|---:|
| Net sales | ₹221,493,139 |
| Contribution profit | ₹69,064,179 |
| Contribution margin | 31.2% |
| Orders | 15,835 |
| Customers | 7,113 |
| Repeat customer rate | 58.8% |
| Average order value | ₹13,988 |

## Business questions

1. How do net sales and contribution profit move month to month?
2. Which product categories contribute the most revenue and profit?
3. How does observed contribution margin vary across discount bands?
4. What share of customers in each acquisition cohort returns in months 1–6?

## Findings in this generated sample

- **Electronics leads net sales** at ₹64,527,100. **Home & Kitchen leads contribution profit** at ₹22,313,505 and a 35.9% contribution margin.
- The **20%+ discount band** shows a 10.7% contribution margin versus 35.4% for the 0% band. This is descriptive only: product and channel mix also vary, so the comparison does not establish that discounts caused the margin difference.
- Average month-3 retention across cohorts with an observable month 3 is **23.4%**; average month-6 retention across cohorts mature enough to observe month 6 is **10.3%**. Newer cohorts are excluded from later-month averages because the observation window is shorter.
- 58.8% of customers have more than one order in the full synthetic observation window. The value is window-dependent and should not be compared without aligning cohort maturity.

## Recommended next analyses

- Review deep-discount rules by category and channel, using contribution profit as a guardrail alongside net sales.
- Test promotion changes with a randomized or matched comparison before making causal claims.
- Monitor retention by cohort with equal follow-up windows and investigate customer-level drivers only when real, permissioned data is available.
- Add returns, taxes, inventory, and customer acquisition cost before treating contribution profit as full business profitability.

## Project contents

- [`dashboard/index.html`](dashboard/index.html) — compact visual walkthrough.
- [`assets/screenshots/`](assets/screenshots/) — social-ready screenshots of the dashboard and its key charts.
- [`data/synthetic/`](data/synthetic/) — synthetic source tables plus compact customer and order-line samples for browsing.
- [`data/powerbi/`](data/powerbi/) — dimension tables and a compact fact-table sample for a Power BI model.
- [`outputs/`](outputs/) — aggregate CSV results, Excel workbook, SQLite database, and data quality summary.
- [`sql/analysis.sql`](sql/analysis.sql) — reusable SQLite queries for monthly KPIs, category economics, discounts, retention, and products.
- [`powerbi/model_guide.md`](powerbi/model_guide.md) and [`powerbi/measures.dax`](powerbi/measures.dax) — relationships, measures, and suggested visuals.
- [`scripts/build_project.py`](scripts/build_project.py) — one-command deterministic data and report builder (Python 3.10+, standard library only).
- [`docs/data_dictionary.md`](docs/data_dictionary.md) — field definitions, metric rules, and synthetic assumptions.

### Preview

![Monthly net sales and contribution profit](assets/monthly_revenue_profit.svg)

![Contribution profit by category](assets/category_profit.svg)

![Customer retention by acquisition cohort](assets/cohort_retention.svg)

![Full dashboard screenshot](assets/screenshots/dashboard.jpg)

## Reproduce the project

From the repository root, run:

```bash
python scripts/build_project.py
```

The fixed seed is `20261205`. The script uses only Python's standard library; it rebuilds the synthetic input tables, Power BI-ready CSVs, SQLite database, aggregate outputs, Excel workbook, SVG charts, dashboard, and this README.

The GitHub repository includes compact sample extracts and the workbook. The full 36,477-row transaction export and SQLite database are generated locally by this script and are not committed, keeping the repository easier to browse and clone.

## Data and metric definitions

- **Gross sales** = list price × quantity.
- **Discount amount** = gross sales × discount rate.
- **Net sales** = gross sales − discount amount. Taxes, returns, and shipping charged to customers are not modeled.
- **Contribution profit** = net sales − product cost − fulfillment cost − channel fee. It is a simulated contribution measure, not accounting profit.
- **Contribution margin** = contribution profit ÷ net sales.
- **Repeat customer rate** = customers with more than one order in the full observation window ÷ customers in the dataset.
- **Monthly cohort retention** = customers from a first-order cohort with at least one order in a given month offset ÷ cohort size. Month 0 is the first-order calendar month.

All currency amounts are simulated INR. Discount, product cost, platform fee, fulfillment, product mix, customer acquisition, and repeat-purchase patterns were chosen for demonstration. The generator contains no personal information and does not attempt to represent an actual retailer.

## Analyst workflow

1. Generate and document deterministic synthetic source data.
2. Build a date/customer/product/region/channel star schema and fact table.
3. Calculate and reconcile business metrics at line, order, month, category, and cohort levels.
4. Explore trends and segment differences with SQL and a lightweight Python reporting pipeline.
5. Deliver Power BI-ready tables, DAX measures, an Excel workbook, and an accessible dashboard preview.
6. State assumptions and limitations so descriptive findings are not presented as causal conclusions.

## Limitations

Synthetic data has designed patterns and is useful for demonstrating analysis mechanics only. It cannot validate real pricing, consumer behavior, market size, or business outcomes. The project excludes returns, taxes, inventory constraints, marketing spend, and fraud. No public data source was used.

