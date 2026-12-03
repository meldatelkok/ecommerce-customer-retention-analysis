"""
01_generate_raw_data.py
Generates a realistic 24-month multi-table e-commerce dataset (2024-01 to 2025-12)
with intentional raw data anomalies (duplicate orders, missing regions, mixed casing,
invalid negative quantities, missing discounts) so the cleaning pipeline demonstrates
authentic production ETL workflows.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
SEED = 2025


def main() -> None:
    rng = np.random.default_rng(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Product Catalog (48 products across 6 categories)
    categories = [
        ("Electronics", 0.32, 0.09, 65, 420),
        ("Home & Kitchen", 0.44, 0.05, 25, 160),
        ("Apparel", 0.52, 0.16, 22, 115),
        ("Beauty & Personal Care", 0.58, 0.03, 14, 72),
        ("Sports & Outdoors", 0.46, 0.07, 28, 195),
        ("Office & Stationery", 0.50, 0.04, 12, 85),
    ]
    products = []
    pid = 1001
    for cat, margin, base_ret, lo, hi in categories:
        for i in range(1, 9):
            unit_price = round(float(rng.uniform(lo, hi)), 2)
            unit_cost = round(unit_price * (1 - margin + rng.uniform(-0.04, 0.04)), 2)
            products.append(
                {
                    "product_id": f"PRD-{pid}",
                    "product_name": f"{cat.split()[0]} Item {i:02d}",
                    "category": cat,
                    "unit_price": unit_price,
                    "unit_cost": unit_cost,
                    "base_return_prob": base_ret,
                }
            )
            pid += 1
    df_products = pd.DataFrame(products)

    # 2. Customers (2,200 customers with behavioral archetypes & acquisition channels)
    n_customers = 2200
    channels = ["Organic Search", "Email / CRM", "Paid Social", "Referral", "Affiliate"]
    channel_weights = [0.30, 0.22, 0.25, 0.13, 0.10]
    regions = ["Western Europe", "Northern Europe", "Central Europe", "Southern Europe", "UK & Ireland"]
    archetypes = ["vip", "loyal", "occasional", "one_timer", "churned_early"]
    arch_weights = [0.10, 0.22, 0.30, 0.22, 0.16]

    start_dt = datetime(2024, 1, 1)
    customers = []
    customer_arch = {}
    for cid in range(1, n_customers + 1):
        cust_id = f"CUST-{cid:05d}"
        arch = str(rng.choice(archetypes, p=arch_weights))
        customer_arch[cust_id] = arch
        # Churned-early and loyal customers mostly joined earlier in 2024
        if arch in ("vip", "loyal", "churned_early"):
            signup_offset = int(rng.integers(0, 320))
        else:
            signup_offset = int(rng.integers(0, 670))
        signup_date = start_dt + timedelta(days=signup_offset)
        channel = str(rng.choice(channels, p=channel_weights))
        region = str(rng.choice(regions))
        # Inject ~3% missing regions into raw data
        if rng.random() < 0.03:
            region = ""
        customers.append(
            {
                "customer_id": cust_id,
                "signup_date": signup_date.strftime("%Y-%m-%d"),
                "region": region,
                "acquisition_channel": channel,
            }
        )
    df_customers = pd.DataFrame(customers)

    # 3. Orders (~14,000 orders across 2024-01-01 to 2025-12-31)
    end_dt = datetime(2025, 12, 31)
    orders = []
    oid = 50001
    prod_records = df_products.to_dict("records")
    # Category purchase weights
    cat_weights_map = {
        "Electronics": 0.20,
        "Home & Kitchen": 0.22,
        "Apparel": 0.20,
        "Beauty & Personal Care": 0.16,
        "Sports & Outdoors": 0.12,
        "Office & Stationery": 0.10,
    }
    p_weights = np.array([cat_weights_map[p["category"]] for p in prod_records])
    p_weights = p_weights / p_weights.sum()

    payment_methods = ["Credit Card", "Debit Card", "Digital Wallet", "Bank Transfer"]

    for cust in customers:
        cid = cust["customer_id"]
        arch = customer_arch[cid]
        signup = datetime.strptime(cust["signup_date"], "%Y-%m-%d")
        max_days = max((end_dt - signup).days, 1)

        if arch == "vip":
            n_orders = int(rng.integers(10, 22))
            window = max_days
        elif arch == "loyal":
            n_orders = int(rng.integers(5, 12))
            window = max_days
        elif arch == "occasional":
            n_orders = int(rng.integers(2, 6))
            window = max_days
        elif arch == "one_timer":
            n_orders = 1
            window = max_days
        else:  # churned_early: bought 2-5 times early, then stopped >120 days before end
            n_orders = int(rng.integers(2, 6))
            window = max(min(max_days - 135, 220), 15)

        for _ in range(n_orders):
            # Seasonal pull toward Q4 (Oct-Dec)
            day_off = int(rng.integers(0, window + 1))
            ord_date = signup + timedelta(days=day_off)
            if ord_date > end_dt:
                ord_date = end_dt - timedelta(days=int(rng.integers(0, 15)))

            prod = prod_records[int(rng.choice(len(prod_records), p=p_weights))]
            qty = int(rng.choice([1, 1, 1, 2, 2, 3, 4]))
            discount_pct = float(rng.choice([0.0, 0.0, 0.0, 0.05, 0.10, 0.15, 0.20]))

            r_draw = rng.random()
            if r_draw < prod["base_return_prob"]:
                status = "Returned"
            elif r_draw < prod["base_return_prob"] + 0.035:
                status = "Cancelled"
            else:
                status = "Delivered"

            # Inject dirty casing (~6%) and missing discount (~2%) for cleaning demo
            if rng.random() < 0.06:
                status = status.lower() if rng.random() < 0.5 else status.upper()
            raw_disc = np.nan if rng.random() < 0.02 else discount_pct

            orders.append(
                {
                    "order_id": f"ORD-{oid}",
                    "order_date": ord_date.strftime("%Y-%m-%d"),
                    "customer_id": cid,
                    "product_id": prod["product_id"],
                    "quantity": qty,
                    "unit_price": prod["unit_price"],
                    "discount_pct": raw_disc,
                    "order_status": status,
                    "payment_method": str(rng.choice(payment_methods, p=[0.48, 0.24, 0.21, 0.07])),
                }
            )
            oid += 1

    df_orders = pd.DataFrame(orders)

    # Inject 65 duplicate order rows & 18 bad negative-quantity rows to test cleaning
    dups = df_orders.sample(65, random_state=SEED)
    bad_qty_idx = df_orders.sample(18, random_state=SEED + 1).index
    df_orders.loc[bad_qty_idx, "quantity"] = -1
    df_orders_raw = pd.concat([df_orders, dups], ignore_index=True)

    df_customers.to_csv(RAW_DIR / "customers_raw.csv", index=False)
    df_products.drop(columns=["base_return_prob"]).to_csv(RAW_DIR / "products_raw.csv", index=False)
    df_orders_raw.to_csv(RAW_DIR / "orders_raw.csv", index=False)

    print(
        f"Generated raw e-commerce files in {RAW_DIR}:\n"
        f"  customers_raw.csv : {len(df_customers):,} rows\n"
        f"  products_raw.csv  : {len(df_products):,} rows\n"
        f"  orders_raw.csv    : {len(df_orders_raw):,} rows (includes injected anomalies)"
    )


if __name__ == "__main__":
    main()
