#!/usr/bin/env python3
"""Build a deterministic, fully synthetic retail analytics portfolio case study.

Uses only Python's standard library. All records and business assumptions are
fictional; the generated data contains no real people or company information.
"""
from __future__ import annotations

import calendar
import csv
import datetime as dt
import html
import json
import math
import random
import sqlite3
import statistics
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
SEED = 20261205
START = dt.date(2024, 1, 1)
END = dt.date(2025, 12, 31)
RNG = random.Random(SEED)

CATEGORIES = ["Electronics", "Home & Kitchen", "Apparel", "Beauty", "Office", "Outdoor"]
CATEGORY_WEIGHT = {
    "Electronics": 0.18, "Home & Kitchen": 0.22, "Apparel": 0.19,
    "Beauty": 0.15, "Office": 0.13, "Outdoor": 0.13,
}
PRICE_BANDS = {
    "Electronics": (1200, 22000), "Home & Kitchen": (300, 8500),
    "Apparel": (350, 4800), "Beauty": (180, 2400),
    "Office": (90, 3200), "Outdoor": (300, 12500),
}
COST_RATIOS = {
    "Electronics": 0.70, "Home & Kitchen": 0.54, "Apparel": 0.49,
    "Beauty": 0.36, "Office": 0.61, "Outdoor": 0.55,
}
DISCOUNT_BANDS = {
    "Electronics": (0.10, 0.36), "Home & Kitchen": (0.08, 0.28),
    "Apparel": (0.12, 0.40), "Beauty": (0.07, 0.25),
    "Office": (0.05, 0.22), "Outdoor": (0.08, 0.30),
}
REGIONS = [
    ("R-N", "North", 0.22), ("R-S", "South", 0.20),
    ("R-E", "East", 0.17), ("R-W", "West", 0.21),
    ("R-C", "Central", 0.12), ("R-NE", "Northeast", 0.08),
]
CHANNELS = [
    ("CH-WEB", "Direct Website", 0.022, 0.50),
    ("CH-MKT", "Marketplace", 0.105, 0.30),
    ("CH-APP", "Mobile App", 0.020, 0.20),
]


def money(value: float) -> float:
    return round(value + 1e-9, 2)


def month_start(value: dt.date) -> dt.date:
    return value.replace(day=1)


def add_months(value: dt.date, months: int) -> dt.date:
    absolute = value.year * 12 + value.month - 1 + months
    year, month0 = divmod(absolute, 12)
    return dt.date(year, month0 + 1, 1)


def month_range(first: dt.date, last: dt.date) -> list[dt.date]:
    result = []
    current = month_start(first)
    while current <= month_start(last):
        result.append(current)
        current = add_months(current, 1)
    return result


def choose_weighted(items: list[tuple[str, float]]) -> str:
    return RNG.choices([item[0] for item in items], weights=[item[1] for item in items], k=1)[0]


def make_products() -> list[dict]:
    rows = []
    for category in CATEGORIES:
        low, high = PRICE_BANDS[category]
        for index in range(1, 9):
            base = RNG.uniform(low, high)
            ratio = min(0.86, max(0.25, COST_RATIOS[category] + RNG.uniform(-0.045, 0.045)))
            product_id = f"P-{category.split()[0][:3].upper()}-{index:02d}"
            rows.append({
                "product_id": product_id,
                "product_name": f"{category} Item {index:02d}",
                "category": category,
                "list_price": money(base),
                "unit_cost_ratio": round(ratio, 4),
            })
    return rows


def seasonality_for_category(month: int) -> dict[str, float]:
    values = dict(CATEGORY_WEIGHT)
    if month in (11, 12):
        values.update({"Electronics": 0.25, "Home & Kitchen": 0.26, "Apparel": 0.17, "Beauty": 0.14})
    elif month in (7, 8):
        values.update({"Apparel": 0.24, "Office": 0.17, "Outdoor": 0.14})
    elif month in (4, 5, 6):
        values.update({"Outdoor": 0.19, "Electronics": 0.19, "Home & Kitchen": 0.20})
    total = sum(values.values())
    return {key: value / total for key, value in values.items()}


def generate_source_data() -> tuple[list[dict], list[dict], list[dict], list[dict], list[dict]]:
    products = make_products()
    by_category: dict[str, list[dict]] = defaultdict(list)
    for product in products:
        by_category[product["category"]].append(product)

    customers: list[dict] = []
    events: list[tuple[dt.date, str, str, str]] = []
    customer_index = 0
    months = month_range(START, END)
    for month_index, month in enumerate(months):
        seasonal_acquisition = {10: 1.14, 11: 1.22, 12: 1.10}.get(month.month, 1.0)
        volume = 252 * (1 + 0.012 * month_index) * seasonal_acquisition
        customer_count = max(20, int(round(volume * RNG.uniform(0.93, 1.07))))
        month_last_day = calendar.monthrange(month.year, month.month)[1]
        for _ in range(customer_count):
            customer_index += 1
            customer_id = f"C{customer_index:06d}"
            first_date = dt.date(month.year, month.month, RNG.randint(1, month_last_day))
            region_id = choose_weighted([(item[0], item[2]) for item in REGIONS])
            customers.append({
                "customer_id": customer_id,
                "first_order_date": first_date.isoformat(),
                "cohort_month": month.isoformat()[:7],
                "region_id": region_id,
            })
            events.append((first_date, customer_id, region_id, "first"))
            repeat_count = RNG.choices(range(7), weights=[0.34, 0.23, 0.18, 0.12, 0.07, 0.04, 0.02], k=1)[0]
            previous = first_date
            for _repeat in range(repeat_count):
                gap = RNG.choices([14, 28, 45, 65, 95, 145], weights=[0.10, 0.20, 0.24, 0.22, 0.16, 0.08], k=1)[0]
                previous = previous + dt.timedelta(days=gap)
                if previous > END:
                    break
                events.append((previous, customer_id, region_id, "repeat"))

    events.sort(key=lambda event: (event[0], event[1], event[3]))
    channel_records = [
        {"channel_id": channel_id, "channel_name": name, "channel_fee_rate": fee}
        for channel_id, name, fee, _weight in CHANNELS
    ]
    channel_fees = {channel_id: fee for channel_id, _name, fee, _weight in CHANNELS}
    channel_weights = [(channel_id, weight) for channel_id, _name, _fee, weight in CHANNELS]
    region_names = {region_id: name for region_id, name, _weight in REGIONS}
    order_lines: list[dict] = []
    order_number = 0
    line_number = 0

    for order_date, customer_id, region_id, _kind in events:
        order_number += 1
        order_id = f"O{order_number:07d}"
        channel_id = choose_weighted(channel_weights)
        line_count = RNG.choices([1, 2, 3, 4], weights=[0.16, 0.46, 0.29, 0.09], k=1)[0]
        category_weights = seasonality_for_category(order_date.month)
        chosen_products: set[str] = set()
        for _line in range(line_count):
            category = choose_weighted(list(category_weights.items()))
            product = RNG.choice(by_category[category])
            while product["product_id"] in chosen_products:
                product = RNG.choice(by_category[category])
            chosen_products.add(product["product_id"])
            quantity = RNG.choices([1, 2, 3, 4], weights=[0.65, 0.25, 0.08, 0.02], k=1)[0]
            discount_probability = 0.24 + (0.13 if order_date.month in (11, 12) else 0) + (0.035 if channel_id == "CH-MKT" else 0)
            if RNG.random() < discount_probability:
                low, high = DISCOUNT_BANDS[category]
                if order_date.month in (11, 12):
                    high = min(0.45, high + 0.07)
                    low = min(high, low + 0.015)
                discount_pct = RNG.uniform(low, high)
            else:
                discount_pct = RNG.uniform(0, 0.045) if RNG.random() < 0.20 else 0.0
            discount_pct = round(discount_pct, 4)
            list_price = float(product["list_price"])
            gross_sales = money(list_price * quantity)
            discount_amount = money(gross_sales * discount_pct)
            net_sales = money(gross_sales - discount_amount)
            cogs = money(list_price * float(product["unit_cost_ratio"]) * quantity)
            fulfillment = money(18 * quantity + gross_sales * 0.018)
            channel_fee = money(net_sales * channel_fees[channel_id])
            contribution = money(net_sales - cogs - fulfillment - channel_fee)
            line_number += 1
            order_lines.append({
                "sales_line_id": f"L{line_number:08d}",
                "order_id": order_id,
                "order_date": order_date.isoformat(),
                "customer_id": customer_id,
                "product_id": product["product_id"],
                "region_id": region_id,
                "channel_id": channel_id,
                "quantity": quantity,
                "list_price": money(list_price),
                "discount_pct": discount_pct,
                "gross_sales": gross_sales,
                "discount_amount": discount_amount,
                "net_sales": net_sales,
                "cogs": cogs,
                "fulfillment_cost": fulfillment,
                "channel_fee": channel_fee,
                "contribution_profit": contribution,
            })

    regions = [{"region_id": region_id, "region_name": name} for region_id, name, _weight in REGIONS]
    return customers, products, regions, channel_records, order_lines


def date_dimension() -> list[dict]:
    rows = []
    current = START
    while current <= END:
        rows.append({
            "date": current.isoformat(),
            "year": current.year,
            "month_number": current.month,
            "month_name": current.strftime("%B"),
            "month": current.isoformat()[:7],
            "quarter": f"Q{((current.month - 1) // 3) + 1}",
            "day_of_week": current.strftime("%A"),
            "is_weekend": int(current.weekday() >= 5),
        })
        current += dt.timedelta(days=1)
    return rows


def export_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow({key: format_csv(value, key) for key, value in row.items()})


def format_csv(value, column: str = "") -> str:
    if isinstance(value, float):
        return f"{value:.4f}" if any(token in column.lower() for token in ("pct", "rate", "ratio")) else f"{value:.2f}"
    return str(value)


def aggregate(lines: list[dict], customers: list[dict], products: list[dict]) -> dict:
    product_map = {p["product_id"]: p for p in products}
    customer_cohort = {c["customer_id"]: c["cohort_month"] for c in customers}
    order_lines: dict[str, list[dict]] = defaultdict(list)
    for line in lines:
        order_lines[line["order_id"]].append(line)

    month_lines: dict[str, list[dict]] = defaultdict(list)
    category_lines: dict[str, list[dict]] = defaultdict(list)
    band_lines: dict[str, list[dict]] = defaultdict(list)
    product_lines: dict[str, list[dict]] = defaultdict(list)
    customer_months: dict[str, set[str]] = defaultdict(set)
    for line in lines:
        month = line["order_date"][:7]
        product = product_map[line["product_id"]]
        month_lines[month].append(line)
        category_lines[product["category"]].append(line)
        product_lines[line["product_id"]].append(line)
        customer_months[line["customer_id"]].add(month)
        pct = line["discount_pct"]
        band = "0%" if pct == 0 else "1–10%" if pct <= 0.10 else "10–20%" if pct <= 0.20 else "20%+"
        band_lines[band].append(line)

    months = month_range(START, END)
    monthly = []
    for month_date in months:
        month = month_date.isoformat()[:7]
        subset = month_lines.get(month, [])
        order_ids = {x["order_id"] for x in subset}
        customer_ids = {x["customer_id"] for x in subset}
        gross = sum(x["gross_sales"] for x in subset)
        discount = sum(x["discount_amount"] for x in subset)
        net = sum(x["net_sales"] for x in subset)
        profit = sum(x["contribution_profit"] for x in subset)
        monthly.append({
            "month": month,
            "orders": len(order_ids),
            "active_customers": len(customer_ids),
            "units": sum(x["quantity"] for x in subset),
            "gross_sales": money(gross),
            "discount_amount": money(discount),
            "net_sales": money(net),
            "cogs": money(sum(x["cogs"] for x in subset)),
            "fulfillment_cost": money(sum(x["fulfillment_cost"] for x in subset)),
            "channel_fee": money(sum(x["channel_fee"] for x in subset)),
            "contribution_profit": money(profit),
            "contribution_margin_pct": round(profit / net, 4) if net else 0,
            "discount_rate_pct": round(discount / gross, 4) if gross else 0,
        })

    categories = []
    for category in CATEGORIES:
        subset = category_lines[category]
        gross = sum(x["gross_sales"] for x in subset)
        discount = sum(x["discount_amount"] for x in subset)
        net = sum(x["net_sales"] for x in subset)
        profit = sum(x["contribution_profit"] for x in subset)
        categories.append({
            "category": category,
            "orders": len({x["order_id"] for x in subset}),
            "units": sum(x["quantity"] for x in subset),
            "gross_sales": money(gross),
            "discount_amount": money(discount),
            "net_sales": money(net),
            "contribution_profit": money(profit),
            "contribution_margin_pct": round(profit / net, 4) if net else 0,
            "avg_discount_pct": round(discount / gross, 4) if gross else 0,
        })
    categories.sort(key=lambda x: x["net_sales"], reverse=True)

    discount_bands = []
    for band in ["0%", "1–10%", "10–20%", "20%+"]:
        subset = band_lines[band]
        gross = sum(x["gross_sales"] for x in subset)
        discount = sum(x["discount_amount"] for x in subset)
        net = sum(x["net_sales"] for x in subset)
        profit = sum(x["contribution_profit"] for x in subset)
        discount_bands.append({
            "discount_band": band,
            "lines": len(subset),
            "orders": len({x["order_id"] for x in subset}),
            "gross_sales": money(gross),
            "discount_amount": money(discount),
            "net_sales": money(net),
            "contribution_profit": money(profit),
            "contribution_margin_pct": round(profit / net, 4) if net else 0,
        })

    top_products = []
    for product_id, subset in product_lines.items():
        p = product_map[product_id]
        net = sum(x["net_sales"] for x in subset)
        profit = sum(x["contribution_profit"] for x in subset)
        top_products.append({
            "product_id": product_id,
            "product_name": p["product_name"],
            "category": p["category"],
            "orders": len({x["order_id"] for x in subset}),
            "units": sum(x["quantity"] for x in subset),
            "net_sales": money(net),
            "contribution_profit": money(profit),
        })
    top_products.sort(key=lambda x: x["net_sales"], reverse=True)

    cohort_members: dict[str, set[str]] = defaultdict(set)
    for customer in customers:
        cohort_members[customer["cohort_month"]].add(customer["customer_id"])
    max_month = month_range(START, END)[-1]
    retention = []
    for cohort in sorted(cohort_members):
        cohort_date = dt.date.fromisoformat(cohort + "-01")
        size = len(cohort_members[cohort])
        for offset in range(7):
            period = add_months(cohort_date, offset)
            if period > max_month:
                break
            active = sum(1 for customer_id in cohort_members[cohort] if period.isoformat()[:7] in customer_months[customer_id])
            retention.append({
                "cohort_month": cohort,
                "months_since_first_order": offset,
                "cohort_size": size,
                "active_customers": active,
                "retention_pct": round(active / size, 4) if size else 0,
            })

    orders = []
    for order_id, subset in order_lines.items():
        first = subset[0]
        orders.append({
            "order_id": order_id,
            "order_date": first["order_date"],
            "customer_id": first["customer_id"],
            "region_id": first["region_id"],
            "channel_id": first["channel_id"],
            "units": sum(x["quantity"] for x in subset),
            "gross_sales": money(sum(x["gross_sales"] for x in subset)),
            "discount_amount": money(sum(x["discount_amount"] for x in subset)),
            "net_sales": money(sum(x["net_sales"] for x in subset)),
            "contribution_profit": money(sum(x["contribution_profit"] for x in subset)),
        })

    gross = sum(x["gross_sales"] for x in lines)
    discount = sum(x["discount_amount"] for x in lines)
    net = sum(x["net_sales"] for x in lines)
    profit = sum(x["contribution_profit"] for x in lines)
    # Count repeat buyers from distinct order records, not from line records.
    orders_by_customer = Counter(order["customer_id"] for order in orders)
    repeat_customers = sum(1 for count in orders_by_customer.values() if count > 1)
    summary = {
        "date_range": f"{START.isoformat()} to {END.isoformat()}",
        "currency": "INR",
        "customers": len(customers),
        "orders": len(orders),
        "sales_lines": len(lines),
        "products": len(products),
        "gross_sales": money(gross),
        "discount_amount": money(discount),
        "net_sales": money(net),
        "contribution_profit": money(profit),
        "contribution_margin_pct": round(profit / net, 4) if net else 0,
        "discount_rate_pct": round(discount / gross, 4) if gross else 0,
        "average_order_value": money(net / len(orders)) if orders else 0,
        "repeat_customers": repeat_customers,
        "repeat_customer_rate_pct": round(repeat_customers / len(customers), 4) if customers else 0,
    }

    # Derived quality diagnostics describe the generated data and calculation consistency.
    customer_ids = {x["customer_id"] for x in customers}
    product_ids = set(product_map)
    line_ids = [x["sales_line_id"] for x in lines]
    order_ids = {x["order_id"] for x in orders}
    quality = [
        {"check": "source", "result": "Deterministic fictional demo data", "value": f"seed={SEED}"},
        {"check": "date_range", "result": "Generated window", "value": summary["date_range"]},
        {"check": "customer_rows", "result": "Count", "value": len(customers)},
        {"check": "order_rows", "result": "Distinct orders", "value": len(orders)},
        {"check": "sales_line_rows", "result": "Count", "value": len(lines)},
        {"check": "duplicate_sales_line_ids", "result": "Count", "value": len(line_ids) - len(set(line_ids))},
        {"check": "orphan_customer_references", "result": "Count", "value": sum(1 for x in lines if x["customer_id"] not in customer_ids)},
        {"check": "orphan_product_references", "result": "Count", "value": sum(1 for x in lines if x["product_id"] not in product_ids)},
        {"check": "orphan_order_references", "result": "Count", "value": sum(1 for x in lines if x["order_id"] not in order_ids)},
        {"check": "net_sales_reconciliation", "result": "Max absolute line variance (INR)", "value": money(max(abs(x["net_sales"] - (x["gross_sales"] - x["discount_amount"])) for x in lines))},
        {"check": "negative_contribution_lines", "result": "Count (possible in promo/channel model)", "value": sum(1 for x in lines if x["contribution_profit"] < 0)},
    ]
    return {
        "summary": summary,
        "monthly": monthly,
        "categories": categories,
        "discount_bands": discount_bands,
        "top_products": top_products[:20],
        "retention": retention,
        "orders": orders,
        "quality": quality,
    }


def build_database(path: Path, customers: list[dict], products: list[dict], regions: list[dict], channels: list[dict], dates: list[dict], lines: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE dim_date (date TEXT PRIMARY KEY, year INTEGER, month_number INTEGER, month_name TEXT, month TEXT, quarter TEXT, day_of_week TEXT, is_weekend INTEGER);
        CREATE TABLE dim_customer (customer_id TEXT PRIMARY KEY, first_order_date TEXT, cohort_month TEXT, region_id TEXT);
        CREATE TABLE dim_product (product_id TEXT PRIMARY KEY, product_name TEXT, category TEXT, list_price REAL, unit_cost_ratio REAL);
        CREATE TABLE dim_region (region_id TEXT PRIMARY KEY, region_name TEXT);
        CREATE TABLE dim_channel (channel_id TEXT PRIMARY KEY, channel_name TEXT, channel_fee_rate REAL);
        CREATE TABLE fact_sales (
            sales_line_id TEXT PRIMARY KEY, order_id TEXT, order_date TEXT, customer_id TEXT,
            product_id TEXT, region_id TEXT, channel_id TEXT, quantity INTEGER, list_price REAL,
            discount_pct REAL, gross_sales REAL, discount_amount REAL, net_sales REAL, cogs REAL,
            fulfillment_cost REAL, channel_fee REAL, contribution_profit REAL,
            FOREIGN KEY(order_date) REFERENCES dim_date(date), FOREIGN KEY(customer_id) REFERENCES dim_customer(customer_id),
            FOREIGN KEY(product_id) REFERENCES dim_product(product_id), FOREIGN KEY(region_id) REFERENCES dim_region(region_id),
            FOREIGN KEY(channel_id) REFERENCES dim_channel(channel_id)
        );
        CREATE INDEX idx_fact_date ON fact_sales(order_date);
        CREATE INDEX idx_fact_customer ON fact_sales(customer_id);
        CREATE INDEX idx_fact_product ON fact_sales(product_id);
    """)
    con.executemany("INSERT INTO dim_date VALUES (?,?,?,?,?,?,?,?)", [tuple(d[k] for k in ["date", "year", "month_number", "month_name", "month", "quarter", "day_of_week", "is_weekend"]) for d in dates])
    con.executemany("INSERT INTO dim_customer VALUES (?,?,?,?)", [tuple(c[k] for k in ["customer_id", "first_order_date", "cohort_month", "region_id"]) for c in customers])
    con.executemany("INSERT INTO dim_product VALUES (?,?,?,?,?)", [tuple(p[k] for k in ["product_id", "product_name", "category", "list_price", "unit_cost_ratio"]) for p in products])
    con.executemany("INSERT INTO dim_region VALUES (?,?)", [(r["region_id"], r["region_name"]) for r in regions])
    con.executemany("INSERT INTO dim_channel VALUES (?,?,?)", [(c["channel_id"], c["channel_name"], c["channel_fee_rate"]) for c in channels])
    con.executemany("INSERT INTO fact_sales VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [tuple(x[k] for k in ["sales_line_id", "order_id", "order_date", "customer_id", "product_id", "region_id", "channel_id", "quantity", "list_price", "discount_pct", "gross_sales", "discount_amount", "net_sales", "cogs", "fulfillment_cost", "channel_fee", "contribution_profit"]) for x in lines])
    con.commit()
    con.close()


def svg_line_chart(title: str, labels: list[str], series: list[tuple[str, list[float], str]], y_prefix: str = "₹") -> str:
    width, height, left, right, top, bottom = 960, 400, 78, 28, 56, 70
    chart_w, chart_h = width - left - right, height - top - bottom
    maximum = max([max(values, default=0) for _name, values, _color in series] + [1])
    maximum = math.ceil(maximum / 100000) * 100000 if maximum > 100000 else maximum
    maximum = max(maximum, 1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             f'<text x="{left}" y="30" font-family="Arial" font-size="20" font-weight="700" fill="#123047">{html.escape(title)}</text>']
    for tick in range(5):
        value = maximum * tick / 4
        y = top + chart_h * (1 - tick / 4)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#e5ebf0"/>')
        parts.append(f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="11" fill="#526777">{y_prefix}{value/1000000:.1f}M</text>')
    for i, label in enumerate(labels):
        x = left + (chart_w * i / max(1, len(labels) - 1))
        if i % 3 == 0 or i == len(labels) - 1:
            parts.append(f'<text x="{x:.1f}" y="{height-38}" text-anchor="middle" font-family="Arial" font-size="10" fill="#526777">{html.escape(label)}</text>')
    for series_index, (name, values, color) in enumerate(series):
        coords = []
        for i, value in enumerate(values):
            x = left + (chart_w * i / max(1, len(values) - 1))
            y = top + chart_h * (1 - value / maximum)
            coords.append((x, y))
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{points}"/>')
        for x, y in coords[::3]:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{color}"/>')
        legend_x = left + series_index * 210
        parts.append(f'<line x1="{legend_x}" y1="{height-13}" x2="{legend_x+24}" y2="{height-13}" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{legend_x+31}" y="{height-9}" font-family="Arial" font-size="12" fill="#324b5e">{html.escape(name)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_bar_chart(title: str, rows: list[dict]) -> str:
    width, height, left, top, row_h = 1040, 400, 190, 64, 48
    rows = rows[:6]
    max_value = max([r["contribution_profit"] for r in rows] + [1])
    chart_w = width - left - 270
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             f'<text x="{left}" y="32" font-family="Arial" font-size="20" font-weight="700" fill="#123047">{html.escape(title)}</text>']
    for i, row in enumerate(rows):
        y = top + i * row_h
        length = chart_w * row["contribution_profit"] / max_value
        parts.append(f'<text x="{left-14}" y="{y+23}" text-anchor="end" font-family="Arial" font-size="13" fill="#324b5e">{html.escape(row["category"])}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{max(0,length):.1f}" height="28" rx="5" fill="#16a085"/>')
        parts.append(f'<text x="{left+length+9:.1f}" y="{y+20}" font-family="Arial" font-size="12" fill="#324b5e">₹{row["contribution_profit"]/1000000:.2f}M · {row["contribution_margin_pct"]:.1%} margin</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_retention(rows: list[dict]) -> str:
    by_cohort: dict[str, dict[int, float]] = defaultdict(dict)
    for row in rows:
        by_cohort[row["cohort_month"]][row["months_since_first_order"]] = row["retention_pct"]
    cohorts = sorted(by_cohort)
    cell_w, cell_h, left, top = 72, 22, 110, 70
    width, height = left + 7 * cell_w + 20, top + len(cohorts) * cell_h + 30
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Monthly cohort retention heatmap">',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             '<text x="110" y="31" font-family="Arial" font-size="20" font-weight="700" fill="#123047">Customer retention by acquisition cohort</text>']
    for offset in range(7):
        x = left + offset * cell_w
        parts.append(f'<text x="{x+cell_w/2}" y="58" text-anchor="middle" font-family="Arial" font-size="11" fill="#526777">M{offset}</text>')
    for r_index, cohort in enumerate(cohorts):
        y = top + r_index * cell_h
        parts.append(f'<text x="{left-12}" y="{y+15}" text-anchor="end" font-family="Arial" font-size="10" fill="#526777">{cohort}</text>')
        for offset, value in by_cohort[cohort].items():
            x = left + offset * cell_w
            shade = int(235 - min(0.75, value) / 0.75 * 120)
            fill = f"rgb({shade},{min(240,shade+18)},{shade})"
            parts.append(f'<rect x="{x+2}" y="{y+1}" width="{cell_w-4}" height="{cell_h-2}" rx="3" fill="{fill}"/>')
            parts.append(f'<text x="{x+cell_w/2}" y="{y+15}" text-anchor="middle" font-family="Arial" font-size="10" fill="#153449">{value:.0%}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def workbook_xml_text(value) -> str:
    return escape(str(value))


def create_xlsx(path: Path, sheets: list[tuple[str, list[list], list[float]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Minimal Office Open XML workbook, generated with the standard library.
    content_types = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
                     '<Default Extension="xml" ContentType="application/xml"/>',
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
                     '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(1, len(sheets) + 1):
        content_types.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    content_types.append('</Types>')
    workbook_sheets = []
    workbook_rels = []
    worksheet_files = {}
    for i, (name, rows, widths) in enumerate(sheets, start=1):
        workbook_sheets.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
        workbook_rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
        worksheet_files[f"xl/worksheets/sheet{i}.xml"] = make_sheet_xml(rows, widths)
    workbook_rels.append(f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<sheets>' + ''.join(workbook_sheets) + '</sheets><calcPr calcId="191029"/></workbook>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + ''.join(workbook_rels) + '</Relationships>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                 '</Relationships>')
    styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
    <styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
      <numFmts count="3"><numFmt numFmtId="164" formatCode="₹#,##0.00"/><numFmt numFmtId="165" formatCode="0.0%"/><numFmt numFmtId="166" formatCode="#,##0"/></numFmts>
      <fonts count="3"><font><sz val="11"/><name val="Aptos"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Aptos"/></font><font><b/><sz val="16"/><color rgb="FF123047"/><name val="Aptos Display"/></font></fonts>
      <fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF123047"/><bgColor indexed="64"/></patternFill></fill></fills>
      <borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><bottom style="thin"><color rgb="FFE1E8EE"/></bottom><left/><right/><top/><diagonal/></border></borders>
      <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
      <cellXfs count="7"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf><xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0"/><xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0"/><xf numFmtId="166" fontId="0" fillId="0" borderId="1" xfId="0"/><xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0"/><xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0"/></cellXfs>
      <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
    </styleSheet>'''
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", ''.join(content_types))
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        archive.writestr("xl/styles.xml", styles)
        for filename, content in worksheet_files.items():
            archive.writestr(filename, content)


def col_letter(index: int) -> str:
    result = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        result = chr(65 + remainder) + result
    return result


def make_sheet_xml(rows: list[list], widths: list[float]) -> str:
    max_col = max((len(row) for row in rows), default=1)
    max_row = len(rows)
    pieces = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
              '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
              f'<dimension ref="A1:{col_letter(max_col)}{max_row}"/>',
              '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
              '<sheetFormatPr defaultRowHeight="18"/><cols>']
    for i, width in enumerate(widths, start=1):
        pieces.append(f'<col min="{i}" max="{i}" width="{width}" customWidth="1"/>')
    pieces.append('</cols><sheetData>')
    for row_index, row in enumerate(rows, start=1):
        pieces.append(f'<row r="{row_index}" customHeight="1" ht="22">')
        for col_index, value in enumerate(row, start=1):
            cell_ref = f"{col_letter(col_index)}{row_index}"
            if row_index == 1:
                style = 1
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                header = str(rows[0][col_index - 1]).lower() if col_index <= len(rows[0]) else ""
                style = 3 if "pct" in header or "rate" in header or "margin" in header else 2 if any(token in header for token in ["sales", "profit", "revenue", "cost", "amount", "price", "value"]) else 4 if any(token in header for token in ["orders", "customers", "units", "lines", "count", "year", "month_number", "offset"]) else 5
                pieces.append(f'<c r="{cell_ref}" s="{style}"><v>{value}</v></c>')
            else:
                pieces.append(f'<c r="{cell_ref}" t="inlineStr" s="5"><is><t xml:space="preserve">{workbook_xml_text(value)}</t></is></c>')
        pieces.append('</row>')
    pieces.append('</sheetData>')
    if max_row > 1:
        pieces.append(f'<autoFilter ref="A1:{col_letter(max_col)}{max_row}"/>')
    pieces.append('</worksheet>')
    return ''.join(pieces)


def write_dashboard(path: Path, summary: dict, categories: list[dict], discount_bands: list[dict], monthly_svg: str, category_svg: str, retention_svg: str) -> None:
    top_category = categories[0]
    high_discount = next(x for x in discount_bands if x["discount_band"] == "20%+")
    repeat_pct = summary["repeat_customer_rate_pct"]
    content = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Retail Profitability & Retention | Portfolio Case Study</title>
<style>
:root{{--ink:#123047;--muted:#526777;--accent:#16a085;--bg:#f4f7fa;--card:#fff;--line:#e1e8ee}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Arial,Helvetica,sans-serif}}header{{background:linear-gradient(120deg,#123047,#205a71);color:white;padding:46px max(24px,calc((100vw - 1120px)/2))}}header p{{max-width:750px;color:#d9e8ef}}main{{max-width:1120px;margin:28px auto;padding:0 20px}}.tag{{display:inline-block;border:1px solid #8fb7c5;border-radius:999px;padding:5px 12px;font-size:12px;letter-spacing:.04em;text-transform:uppercase}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:22px 0}}.card,.panel{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;box-shadow:0 3px 12px #1230470b}}.card small{{display:block;color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.06em}}.card strong{{display:block;font-size:24px;margin-top:4px}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}.wide{{grid-column:1/-1}}h2{{font-size:20px;margin:0 0 14px}}.panel img{{width:100%;height:auto}}.finding-list{{padding-left:20px;color:#2a4456}}.note{{background:#eaf3f4;border-left:4px solid var(--accent);padding:14px 16px;border-radius:7px;color:#264556}}footer{{color:var(--muted);font-size:13px;margin:30px 0 50px}}a{{color:#087e78}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}.wide{{grid-column:auto}}}}
</style></head><body>
<header><span class="tag">Portfolio case study · Synthetic demo</span><h1>Retail Profitability & Customer Retention</h1><p>A reproducible analyst workflow exploring how discounts, product mix, and repeat purchasing shape contribution profit in a fictional omnichannel retailer.</p></header>
<main><section class="cards">
<div class="card"><small>Net sales</small><strong>₹{summary['net_sales']:,.0f}</strong></div>
<div class="card"><small>Contribution profit</small><strong>₹{summary['contribution_profit']:,.0f}</strong></div>
<div class="card"><small>Contribution margin</small><strong>{summary['contribution_margin_pct']:.1%}</strong></div>
<div class="card"><small>Orders · Customers</small><strong>{summary['orders']:,} · {summary['customers']:,}</strong></div>
</section>
<section class="grid">
<article class="panel wide"><h2>Monthly performance</h2><img src="../assets/monthly_revenue_profit.svg" alt="Monthly net sales and contribution profit line chart"></article>
<article class="panel"><h2>Category contribution</h2><img src="../assets/category_profit.svg" alt="Contribution profit and margin by category"></article>
<article class="panel"><h2>Retention by cohort</h2><img src="../assets/cohort_retention.svg" alt="Cohort retention heatmap"></article>
<article class="panel wide"><h2>What the simulated data suggests</h2><ul class="finding-list">
<li>{top_category['category']} is the largest category by net sales in this generated sample, contributing ₹{top_category['contribution_profit']:,.0f} at a {top_category['contribution_margin_pct']:.1%} contribution margin.</li>
<li>Lines in the 20%+ discount band have a {high_discount['contribution_margin_pct']:.1%} contribution margin; use this as a prompt to review promotion guardrails, not as a causal estimate.</li>
<li>{repeat_pct:.1%} of simulated customers place more than one order in the observation window. Compare cohort curves before judging newer cohorts, which have less time to repeat.</li>
</ul><div class="note"><strong>Data note:</strong> every record is fictional and generated by a fixed-seed script. Pricing, cost, discount, channel-fee, and fulfillment assumptions are illustrative. Nothing here describes a real employer, customer, or market.</div></article>
</section><footer>Built with Python standard library, SQLite, SQL, Excel-compatible outputs, and Power BI-ready tables. Analysis window: {summary['date_range']}. Currency: INR. See the README and data dictionary for definitions and limitations.</footer></main></body></html>'''
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def create_readme(summary: dict, categories: list[dict], discount_bands: list[dict], retention: list[dict]) -> str:
    largest = categories[0]
    top_profit = max(categories, key=lambda row: row["contribution_profit"])
    high_discount = next(x for x in discount_bands if x["discount_band"] == "20%+")
    low_discount = next(x for x in discount_bands if x["discount_band"] in ("1–10%", "0%"))
    m3 = [x["retention_pct"] for x in retention if x["months_since_first_order"] == 3]
    m6 = [x["retention_pct"] for x in retention if x["months_since_first_order"] == 6]
    m3_avg = statistics.mean(m3) if m3 else 0
    m6_avg = statistics.mean(m6) if m6 else 0
    return f'''# Retail Profitability & Customer Retention Analysis

**Portfolio case study for Data Analyst roles** · **Synthetic demo data** · **Python · SQL · Excel · Power BI**

> This project uses fully fictional, deterministic records. The results illustrate an analysis workflow; they are not claims about a real company, customers, or market.

## Executive summary

This case study examines a fictional omnichannel retailer over **{summary['date_range']}**. It focuses on the decisions an analyst can support with transaction-level data: where sales convert to contribution profit, how discount depth relates to margin, which categories lead on revenue and profit, and how repeat purchasing changes by acquisition cohort.

| KPI | Synthetic result |
|---|---:|
| Net sales | ₹{summary['net_sales']:,.0f} |
| Contribution profit | ₹{summary['contribution_profit']:,.0f} |
| Contribution margin | {summary['contribution_margin_pct']:.1%} |
| Orders | {summary['orders']:,} |
| Customers | {summary['customers']:,} |
| Repeat customer rate | {summary['repeat_customer_rate_pct']:.1%} |
| Average order value | ₹{summary['average_order_value']:,.0f} |

## Business questions

1. How do net sales and contribution profit move month to month?
2. Which product categories contribute the most revenue and profit?
3. How does observed contribution margin vary across discount bands?
4. What share of customers in each acquisition cohort returns in months 1–6?

## Findings in this generated sample

- **{largest['category']} leads net sales** at ₹{largest['net_sales']:,.0f}. **{top_profit['category']} leads contribution profit** at ₹{top_profit['contribution_profit']:,.0f} and a {top_profit['contribution_margin_pct']:.1%} contribution margin.
- The **20%+ discount band** shows a {high_discount['contribution_margin_pct']:.1%} contribution margin versus {low_discount['contribution_margin_pct']:.1%} for the {low_discount['discount_band']} band. This is descriptive only: product and channel mix also vary, so the comparison does not establish that discounts caused the margin difference.
- Average month-3 retention across cohorts with an observable month 3 is **{m3_avg:.1%}**; average month-6 retention across cohorts mature enough to observe month 6 is **{m6_avg:.1%}**. Newer cohorts are excluded from later-month averages because the observation window is shorter.
- {summary['repeat_customer_rate_pct']:.1%} of customers have more than one order in the full synthetic observation window. The value is window-dependent and should not be compared without aligning cohort maturity.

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

The fixed seed is `{SEED}`. The script uses only Python's standard library; it rebuilds the synthetic input tables, Power BI-ready CSVs, SQLite database, aggregate outputs, Excel workbook, SVG charts, dashboard, and this README.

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
'''


def main() -> None:
    source_dir = ROOT / "data" / "synthetic"
    pbi_dir = ROOT / "data" / "powerbi"
    out_dir = ROOT / "outputs"
    assets_dir = ROOT / "assets"
    for directory in [source_dir, pbi_dir, out_dir, assets_dir, ROOT / "dashboard"]:
        directory.mkdir(parents=True, exist_ok=True)

    customers, products, regions, channels, lines = generate_source_data()
    dates = date_dimension()
    results = aggregate(lines, customers, products)

    for filename, rows in [
        ("customers.csv", customers), ("products.csv", products), ("regions.csv", regions),
        ("channels.csv", channels), ("order_lines.csv", lines),
    ]:
        export_csv(source_dir / filename, rows)
    export_csv(source_dir / "customers_sample.csv", customers[:200])
    export_csv(source_dir / "order_lines_sample.csv", lines[:200])
    for filename, rows in [
        ("dim_customer.csv", customers), ("dim_product.csv", products),
        ("dim_region.csv", regions), ("dim_channel.csv", channels),
        ("dim_date.csv", dates), ("fact_sales.csv", lines),
    ]:
        export_csv(pbi_dir / filename, rows)
    export_csv(pbi_dir / "dim_customer_sample.csv", customers[:200])
    export_csv(pbi_dir / "fact_sales_sample.csv", lines[:200])
    for filename, key in [
        ("monthly_kpis.csv", "monthly"), ("category_performance.csv", "categories"),
        ("discount_analysis.csv", "discount_bands"), ("cohort_retention.csv", "retention"),
        ("top_products.csv", "top_products"), ("order_summary.csv", "orders"),
        ("data_quality.csv", "quality"),
    ]:
        export_csv(out_dir / filename, results[key])
    (out_dir / "summary.json").write_text(json.dumps(results["summary"], indent=2), encoding="utf-8")
    build_database(out_dir / "retail_demo.sqlite", customers, products, regions, channels, dates, lines)

    monthly_svg = svg_line_chart(
        "Monthly net sales and contribution profit",
        [x["month"] for x in results["monthly"]],
        [("Net sales", [x["net_sales"] for x in results["monthly"]], "#167d9a"),
         ("Contribution profit", [x["contribution_profit"] for x in results["monthly"]], "#16a085")],
    )
    category_svg = svg_bar_chart("Contribution profit and margin by category", results["categories"])
    retention_svg = svg_retention(results["retention"])
    (assets_dir / "monthly_revenue_profit.svg").write_text(monthly_svg, encoding="utf-8")
    (assets_dir / "category_profit.svg").write_text(category_svg, encoding="utf-8")
    (assets_dir / "cohort_retention.svg").write_text(retention_svg, encoding="utf-8")

    summary = results["summary"]
    summary_rows = [["Metric", "Value", "Definition"]]
    summary_definitions = {
        "net_sales": "Gross sales less simulated discounts, INR",
        "contribution_profit": "Net sales less product cost, fulfillment, and channel fees, INR",
        "contribution_margin_pct": "Contribution profit divided by net sales",
        "orders": "Distinct synthetic order IDs",
        "customers": "Distinct anonymized synthetic customer IDs",
        "repeat_customer_rate_pct": "Customers with 2+ orders divided by all customers",
        "average_order_value": "Net sales divided by distinct orders, INR",
    }
    for key, label in [("net_sales", "Net sales (INR)"), ("contribution_profit", "Contribution profit (INR)"),
                       ("contribution_margin_pct", "Contribution margin"), ("orders", "Orders"),
                       ("customers", "Customers"), ("repeat_customer_rate_pct", "Repeat customer rate"),
                       ("average_order_value", "Average order value (INR)")]:
        summary_rows.append([label, summary[key], summary_definitions[key.split(" (")[0] if " (" in key else key]])

    dictionary_rows = [["Field / concept", "Definition"]]
    for row in [
        ("gross_sales", "List price × quantity; before discounts."),
        ("discount_amount", "Gross sales × discount_pct."),
        ("net_sales", "Gross sales − discount amount; excludes taxes, returns, and customer shipping."),
        ("cogs", "Simulated product cost based on list price and category/product cost ratio."),
        ("fulfillment_cost", "Simulated pick/pack and fulfillment cost: INR 18 per unit plus 1.8% of gross sales."),
        ("channel_fee", "Simulated channel fee applied to net sales at the channel's modeled fee rate."),
        ("contribution_profit", "Net sales − COGS − fulfillment cost − channel fee."),
        ("discount_pct", "Discount as a decimal fraction; 0.10 represents 10%."),
        ("cohort_month", "Calendar month of a customer's first order."),
        ("synthetic data", "All records and business parameters are fictional and reproducible using the documented seed."),
    ]:
        dictionary_rows.append(list(row))

    workbook_sheets = [
        ("Executive Summary", summary_rows, [32, 22, 76]),
        ("Monthly KPIs", [list(results["monthly"][0].keys())] + [list(x.values()) for x in results["monthly"]], [14, 12, 18, 12, 18, 18, 18, 18, 22, 16, 22, 22, 18]),
        ("Category Performance", [list(results["categories"][0].keys())] + [list(x.values()) for x in results["categories"]], [22, 12, 12, 18, 18, 18, 22, 22, 18]),
        ("Discount Analysis", [list(results["discount_bands"][0].keys())] + [list(x.values()) for x in results["discount_bands"]], [20, 12, 12, 18, 18, 18, 22, 22]),
        ("Cohort Retention", [list(results["retention"][0].keys())] + [list(x.values()) for x in results["retention"]], [18, 22, 14, 18, 16]),
        ("Top Products", [list(results["top_products"][0].keys())] + [list(x.values()) for x in results["top_products"]], [18, 26, 20, 12, 12, 18, 22]),
        ("Data Dictionary", dictionary_rows, [30, 98]),
    ]
    create_xlsx(out_dir / "retail_analysis_workbook.xlsx", workbook_sheets)
    write_dashboard(ROOT / "dashboard" / "index.html", summary, results["categories"], results["discount_bands"], monthly_svg, category_svg, retention_svg)
    readme = create_readme(summary, results["categories"], results["discount_bands"], results["retention"])
    (ROOT / "README.md").write_text(readme, encoding="utf-8")

    print(json.dumps({
        "project": "Retail Profitability & Customer Retention Analysis",
        "seed": SEED,
        "summary": summary,
        "category_leader": results["categories"][0],
        "profit_leader": max(results["categories"], key=lambda x: x["contribution_profit"]),
        "discount_bands": results["discount_bands"],
        "outputs": [str(p.relative_to(ROOT)) for p in sorted(ROOT.rglob("*")) if p.is_file() and ".git" not in p.parts],
    }, indent=2))


if __name__ == "__main__":
    main()


