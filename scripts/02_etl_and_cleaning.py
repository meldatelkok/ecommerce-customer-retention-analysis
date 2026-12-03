"""
02_etl_and_cleaning.py
End-to-end Python (Pandas) data cleaning, anomaly handling, feature engineering,
SQLite relational database loading, and Power BI star-schema CSV export.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "cleaned"
PBI_DIR = BASE_DIR / "powerbi" / "data"
DB_PATH = BASE_DIR / "data" / "ecommerce.db"


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    PBI_DIR.mkdir(parents=True, exist_ok=True)

    customers = pd.read_csv(RAW_DIR / "customers_raw.csv")
    products = pd.read_csv(RAW_DIR / "products_raw.csv")
    orders_raw = pd.read_csv(RAW_DIR / "orders_raw.csv")

    audit = {
        "raw_order_rows": int(len(orders_raw)),
        "raw_customer_rows": int(len(customers)),
        "raw_product_rows": int(len(products)),
    }

    # 1. Clean Customers
    missing_regions = int(customers["region"].isna().sum() + (customers["region"].fillna("") == "").sum())
    customers["region"] = customers["region"].fillna("").replace("", "Unknown / Unassigned")
    customers["signup_date"] = pd.to_datetime(customers["signup_date"]).dt.strftime("%Y-%m-%d")
    audit["missing_regions_imputed"] = missing_regions

    # 2. Clean Orders
    orders = orders_raw.copy()
    before_dedup = len(orders)
    orders = orders.drop_duplicates(subset=["order_id"], keep="first")
    audit["duplicate_orders_removed"] = int(before_dedup - len(orders))

    # Remove invalid non-positive quantities
    invalid_qty = int((orders["quantity"] <= 0).sum())
    orders = orders[orders["quantity"] > 0].copy()
    audit["invalid_negative_qty_removed"] = invalid_qty

    # Normalize status casing
    raw_non_title = int((orders["order_status"] != orders["order_status"].str.title()).sum())
    orders["order_status"] = orders["order_status"].str.strip().str.title()
    audit["status_casing_standardized"] = raw_non_title

    # Impute missing discount_pct with 0.0
    missing_disc = int(orders["discount_pct"].isna().sum())
    orders["discount_pct"] = orders["discount_pct"].fillna(0.0).clip(0.0, 0.5)
    audit["missing_discounts_imputed"] = missing_disc

    # Join unit_cost & compute financial metrics
    orders = orders.merge(products[["product_id", "unit_cost"]], on="product_id", how="left")
    orders["gross_revenue"] = (orders["quantity"] * orders["unit_price"] * (1 - orders["discount_pct"])).round(2)
    # Returned & Cancelled orders yield 0 realized net revenue and 0 gross profit
    orders["net_revenue"] = orders.apply(
        lambda r: r["gross_revenue"] if r["order_status"] == "Delivered" else 0.0, axis=1
    ).round(2)
    orders["cogs"] = orders.apply(
        lambda r: round(r["quantity"] * r["unit_cost"], 2) if r["order_status"] == "Delivered" else 0.0, axis=1
    )
    orders["gross_profit"] = (orders["net_revenue"] - orders["cogs"]).round(2)
    orders["order_date"] = pd.to_datetime(orders["order_date"]).dt.strftime("%Y-%m-%d")

    audit["clean_order_rows"] = int(len(orders))

    # 3. Save cleaned CSVs
    customers.to_csv(CLEAN_DIR / "customers_clean.csv", index=False)
    products.to_csv(CLEAN_DIR / "products_clean.csv", index=False)
    orders.to_csv(CLEAN_DIR / "orders_clean.csv", index=False)
    (CLEAN_DIR / "cleaning_audit_log.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    # 4. Load into SQLite Relational Database
    if DB_PATH.exists():
        DB_PATH.unlink()
    with sqlite3.connect(DB_PATH) as conn:
        customers.to_sql("customers", conn, index=False, if_exists="replace")
        products.to_sql("products", conn, index=False, if_exists="replace")
        orders.to_sql("orders", conn, index=False, if_exists="replace")
        conn.execute("CREATE INDEX idx_orders_date ON orders(order_date);")
        conn.execute("CREATE INDEX idx_orders_customer ON orders(customer_id);")
        conn.execute("CREATE INDEX idx_orders_product ON orders(product_id);")

    # 5. Export Power BI Star-Schema Tables
    date_range = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame(
        {
            "date_key": date_range.strftime("%Y-%m-%d"),
            "year": date_range.year,
            "quarter": "Q" + date_range.quarter.astype(str),
            "year_quarter": date_range.year.astype(str) + "-Q" + date_range.quarter.astype(str),
            "month_num": date_range.month,
            "month_name": date_range.strftime("%b"),
            "year_month": date_range.strftime("%Y-%m"),
            "day_of_week": date_range.strftime("%A"),
            "is_weekend": date_range.dayofweek >= 5,
        }
    )
    dim_date.to_csv(PBI_DIR / "dim_date.csv", index=False)
    customers.to_csv(PBI_DIR / "dim_customers.csv", index=False)
    products.to_csv(PBI_DIR / "dim_products.csv", index=False)
    orders.to_csv(PBI_DIR / "fact_orders.csv", index=False)

    print("ETL & Cleaning completed successfully:")
    print(json.dumps(audit, indent=2))
    print(f"SQLite DB written -> {DB_PATH}")
    print(f"Power BI Star Schema exported -> {PBI_DIR}")


if __name__ == "__main__":
    main()
