-- SQLite schema for the generated retail_demo.sqlite database.
-- The source tables are synthetic and contain no personal information.
PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date TEXT PRIMARY KEY,
    year INTEGER NOT NULL,
    month_number INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    month TEXT NOT NULL,
    quarter TEXT NOT NULL,
    day_of_week TEXT NOT NULL,
    is_weekend INTEGER NOT NULL
);

CREATE TABLE dim_customer (
    customer_id TEXT PRIMARY KEY,
    first_order_date TEXT NOT NULL,
    cohort_month TEXT NOT NULL,
    region_id TEXT NOT NULL
);

CREATE TABLE dim_product (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    list_price REAL NOT NULL,
    unit_cost_ratio REAL NOT NULL
);

CREATE TABLE dim_region (
    region_id TEXT PRIMARY KEY,
    region_name TEXT NOT NULL
);

CREATE TABLE dim_channel (
    channel_id TEXT PRIMARY KEY,
    channel_name TEXT NOT NULL,
    channel_fee_rate REAL NOT NULL
);

CREATE TABLE fact_sales (
    sales_line_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    order_date TEXT NOT NULL REFERENCES dim_date(date),
    customer_id TEXT NOT NULL REFERENCES dim_customer(customer_id),
    product_id TEXT NOT NULL REFERENCES dim_product(product_id),
    region_id TEXT NOT NULL REFERENCES dim_region(region_id),
    channel_id TEXT NOT NULL REFERENCES dim_channel(channel_id),
    quantity INTEGER NOT NULL,
    list_price REAL NOT NULL,
    discount_pct REAL NOT NULL,
    gross_sales REAL NOT NULL,
    discount_amount REAL NOT NULL,
    net_sales REAL NOT NULL,
    cogs REAL NOT NULL,
    fulfillment_cost REAL NOT NULL,
    channel_fee REAL NOT NULL,
    contribution_profit REAL NOT NULL
);

CREATE INDEX idx_fact_sales_date ON fact_sales(order_date);
CREATE INDEX idx_fact_sales_customer ON fact_sales(customer_id);
CREATE INDEX idx_fact_sales_product ON fact_sales(product_id);

