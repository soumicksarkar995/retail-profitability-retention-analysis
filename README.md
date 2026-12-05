# Retail Profitability & Customer Retention Analysis

**Portfolio case study for Data Analyst roles** · **Python · SQL · Excel · Power BI-ready model**

> This is a fictional, deterministic demo. Every row, assumption, and reported result is synthetic; nothing describes a real business or customer.

## Project overview

A reproducible analysis of how product mix, discounts, sales channels, and repeat purchasing affect contribution profit in a fictional omnichannel retailer. The analysis window is 2024–2025, with simulated INR amounts.

Questions explored:

- How do monthly net sales and contribution profit move?
- Which categories lead on revenue and contribution profit?
- How does observed margin vary across discount bands?
- How do customer cohorts return in months 1–6?

## Illustrative findings

- **7,113 synthetic customers**, **15,835 orders**, and **36,477 sales lines**.
- Net sales of **₹221.5M** and contribution profit of **₹69.1M** in the generated sample.
- Electronics leads net sales; Home & Kitchen leads contribution profit.
- The 20%+ discount band has a 10.7% contribution margin versus 35.4% with no discount. This is descriptive only; product and channel mix differ, so the comparison is not causal.

## Reproduce

From the repository root:

```bash
python scripts/build_project.py
```

Python 3.10+ is enough; the builder uses the standard library and fixed seed `20261205`. It creates the full synthetic dataset, Power BI model tables, SQLite database, aggregate results, workbook, charts, and dashboard.

The repository includes compact sample extracts, the aggregate results, and an Excel workbook. The full 36,477-row transaction table and SQLite database are generated locally rather than committed.

## Tools and deliverables

- **Python:** deterministic synthetic-data generation and analysis pipeline.
- **SQL / SQLite:** reusable queries for trends, category economics, discount bands, retention, and product ranking.
- **Excel:** workbook with executive summary, monthly KPIs, category and discount views, retention, and data definitions.
- **Power BI:** star-schema samples, model guide, and starter DAX measures.
- **Dashboard:** [open the static preview](dashboard/index.html).

Start with [the data dictionary](docs/data_dictionary.md), [SQL analysis](sql/analysis.sql), [Power BI model guide](powerbi/model_guide.md), and [the Excel workbook](outputs/retail_analysis_workbook.xlsx).

## Interpretation limits

The data is designed for demonstrating an analyst workflow. Prices, costs, discounts, channel fees, seasonality, customer acquisition, and repeat purchasing are modeled assumptions. Contribution profit is not accounting profit. Returns, taxes, inventory, customer acquisition cost, and fraud are excluded. Discount comparisons are descriptive, not causal.
