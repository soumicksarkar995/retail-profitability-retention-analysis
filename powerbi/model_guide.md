# Power BI model guide

## Load the tables

Import the CSV files from `data/powerbi/`. Set `dim_date[date]` and `fact_sales[order_date]` to Date, currency amounts to Decimal Number, counts to Whole Number, and rate fields to Decimal Number. Format rate measures as percentages and amount measures as INR.

## Relationships

Create one-to-many, single-direction relationships from each dimension to `fact_sales`:

| One side | Many side | Purpose |
|---|---|---|
| `dim_date[date]` | `fact_sales[order_date]` | Calendar slicing |
| `dim_customer[customer_id]` | `fact_sales[customer_id]` | Customer and cohort slicing |
| `dim_product[product_id]` | `fact_sales[product_id]` | Product/category slicing |
| `dim_region[region_id]` | `fact_sales[region_id]` | Geography slicing |
| `dim_channel[channel_id]` | `fact_sales[channel_id]` | Channel slicing |

Mark `dim_date` as the date table using its `date` column. Keep the fact table at sales-line grain. Do not sum distinct orders across dimensions without using the provided distinct-count measure.

## Suggested report pages

1. **Executive overview:** net sales, contribution profit, margin, order count, monthly trend.
2. **Category and promotions:** contribution profit by category/channel, discount band, and a clearly labeled margin view.
3. **Customer retention:** cohort month by months since first order; show cohort size and retention percentage together.

Use `powerbi/measures.dax` for starter measures. The discount comparison is descriptive and confounded by product and channel mix; do not label it causal.

