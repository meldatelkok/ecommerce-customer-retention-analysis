# E-Commerce Sales & Customer Retention Analysis

![SQL](https://img.shields.io/badge/SQL-CTEs%20%7C%20Window%20Functions-336791?style=flat-square&logo=postgresql&logoColor=white)
![Python](https://img.shields.io/badge/Python-Pandas%20%7C%20NumPy%20%7C%20Plotly-3776AB?style=flat-square&logo=python&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema%20%26%20DAX-F2C811?style=flat-square&logo=powerbi&logoColor=black)
![Analytics](https://img.shields.io/badge/Focus-RFM%20%26%20Churn%20Analytics-10B981?style=flat-square)

An end-to-end **Data Analytics & Business Intelligence** project analyzing 24 months of multi-channel e-commerce transactions (`11,104` cleaned orders across `2,152` active buyers) using **Python (Pandas)**, **SQL (SQLite CTEs & Window Functions)**, and **Power BI (Star Schema & DAX)** to uncover revenue drivers, segment customer lifetime value (RFM), and quantify churn risk.

![Executive Dashboard Preview](assets/executive_dashboard.svg)

---

## Executive Summary & Key Findings

| Metric | Value | Business Insight |
| :--- | :---: | :--- |
| **Net Revenue (Delivered)** | **$2.17M** | `$773.7K` gross profit (**35.6%** overall gross margin) |
| **Revenue Concentration (Pareto)** | **65.3%** | Top **32.8%** of buyers (`Champions` + `Loyal`) drive `$1.42M` in revenue |
| **Churn Win-Back Opportunity** | **$346.2K** | `350` previously high-value buyers (`At Risk` + `Hibernating`) inactive >175 days |
| **Overall Return Rate** | **7.2%** | **Apparel** spikes to **14.23%** (nearly 2× company average), eroding margin |
| **Repeat Purchase Rate** | **75.7%** | Strong baseline retention, with upside in converting `Potential Loyalists` |

---

## Architecture & Analytical Workflow

```mermaid
flowchart LR
    A["Raw CSV Data<br/>(Orders, Customers, Products)"] --> B["Python ETL & Cleaning<br/>(02_etl_and_cleaning.py)"]
    B --> C["SQLite Relational DB<br/>(data/ecommerce.db)"]
    B --> D["Power BI Star Schema<br/>(powerbi/data/*.csv)"]
    C --> E["SQL Analytics Suite<br/>(Revenue, RFM, Cohorts, Churn)"]
    E --> F["Interactive Plotly Dashboard<br/>& Executive KPI Report"]
    D --> G["Power BI Desktop<br/>(DAX Measures & Slicers)"]
```

### Data Cleaning & Quality Audit (Python / Pandas)
Before loading into SQLite, [`scripts/02_etl_and_cleaning.py`](scripts/02_etl_and_cleaning.py) automatically resolves raw transactional anomalies:
- **65** duplicate order records removed (`order_id` deduplication)
- **18** corrupted negative-quantity rows filtered out
- **704** inconsistent order status strings normalized (`delivered`, `DELIVERED` → `Delivered`)
- **246** missing discount values imputed (`0.0`) & **144** missing regions standardized

---

## SQL RFM Customer Segmentation Results

Computed via SQL CTEs and `NTILE(5)` window functions in [`sql/03_rfm_customer_segmentation.sql`](sql/03_rfm_customer_segmentation.sql):

| RFM Segment | Customers | Share (%) | Avg Recency (Days) | Avg Orders | Avg CLV ($) | Total Net Revenue ($) | Revenue Share (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Champions** | 451 | 21.0% | 27.2 | 9.76 | $2,284 | $1,030,115 | **47.4%** |
| **Loyal Customers** | 255 | 11.9% | 72.7 | 7.38 | $1,526 | $389,014 | **17.9%** |
| **At Risk** | 274 | 12.7% | 178.8 | 4.60 | $1,045 | $286,222 | **13.2%** |
| **Lost / Low Engagement** | 752 | 34.9% | 305.7 | 1.91 | $339 | $254,767 | **11.7%** |
| **Potential Loyalists** | 253 | 11.8% | 25.3 | 2.86 | $565 | $143,069 | **6.6%** |
| **Hibernating High-Value** | 76 | 3.5% | 331.2 | 1.66 | $789 | $59,939 | **2.8%** |
| **New / Recent Buyers** | 91 | 4.2% | 31.5 | 1.00 | $114 | $10,414 | **0.5%** |

---

## Category Revenue & Margin Breakdown

| Category | Orders | Net Revenue ($) | Gross Profit ($) | Gross Margin (%) | Return Rate (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Electronics** | 2,243 | $1,114,824 | $310,217 | 27.8% | 8.43% |
| **Home & Kitchen** | 2,416 | $331,986 | $126,684 | 38.2% | 4.80% |
| **Apparel** | 2,213 | $253,802 | $121,141 | 47.7% | **14.23%** |
| **Sports & Outdoors** | 1,375 | $249,026 | $102,525 | 41.2% | 6.47% |
| **Beauty & Personal Care** | 1,753 | $142,756 | $76,363 | **53.5%** | **2.97%** |
| **Office & Stationery** | 1,104 | $81,147 | $36,722 | 45.3% | 3.89% |

---

## Actionable Business Recommendations

1. **Targeted Win-Back Campaign for `At Risk` Buyers (`$286K` Revenue Pool):**
   Trigger automated CRM reactivation emails with personalized 10–15% loyalty vouchers for the **274 `At Risk` customers** (historical avg CLV `$1,045`, inactive ~179 days). Recovering just 20% yields **~$57K** in incremental annual revenue.
2. **Reduce Apparel Return Leakage (`14.23%` Return Rate):**
   Audit top-returned apparel SKUs for sizing discrepancies, add fit-prediction guides, and incentivize instant store-credit exchanges over cash refunds. Cutting Apparel returns from 14.2% to 9.0% recovers **~$16K+** in net sales.
3. **Cross-Sell High-Margin Categories to Electronics Champions:**
   Electronics drives 51% of net sales at a 27.8% margin, whereas **Beauty (53.5%)** and **Home & Kitchen (38.2%)** deliver superior profitability with low return rates (<5%). Bundle cross-category offers to lift blended gross margin.
4. **Convert `Potential Loyalists` (`253` Recent Repeat Buyers):**
   Enroll this fast-growing segment (avg recency 25 days, 2.86 orders) into a tiered VIP rewards program to accelerate migration into `Champions`.

---

## Repository Structure

```text
ecommerce-customer-retention-analysis/
├── assets/
│   └── executive_dashboard.svg          # Vector executive dashboard preview
├── dashboard/
│   └── executive_dashboard.html         # Interactive Plotly 4-panel executive dashboard
├── data/
│   ├── raw/                             # Raw transactional CSVs (with realistic anomalies)
│   └── cleaned/                         # Cleaned tables + JSON data quality audit log
├── outputs/                             # Exported SQL result tables & executive summary JSON
├── powerbi/
│   ├── data/                            # Star-schema CSVs (fact_orders, dim_customers/products/date)
│   └── DAX_Measures.md                  # Ready-to-use Power BI DAX measures & data model blueprint
├── scripts/
│   ├── 01_generate_raw_data.py          # Deterministic 24-month raw dataset generator
│   ├── 02_etl_and_cleaning.py           # Pandas cleaning, SQLite load & Power BI export
│   └── 03_run_sql_and_dashboard.py      # SQL runner + Plotly HTML & SVG dashboard builder
├── sql/
│   ├── 01_data_quality_audit.sql        # Row counts, status breakdown & integrity checks
│   ├── 02_revenue_and_category_analysis.sql  # Monthly MoM growth (LAG) & category profitability
│   ├── 03_rfm_customer_segmentation.sql # CTE + NTILE(5) RFM segmentation
│   └── 04_cohort_retention_and_churn.sql # Channel churn risk & quarterly cohort retention
├── requirements.txt
└── README.md
```

---

## How to Reproduce Locally

```bash
# Install dependencies
pip install -r requirements.txt

# 1. Generate raw e-commerce dataset
python scripts/01_generate_raw_data.py

# 2. Run Pandas cleaning, build SQLite DB & export Power BI star schema
python scripts/02_etl_and_cleaning.py

# 3. Execute all SQL queries and build interactive Plotly + SVG dashboards
python scripts/03_run_sql_and_dashboard.py
```

Open `dashboard/executive_dashboard.html` in any web browser for interactive hover/zoom exploration, or import `powerbi/data/*.csv` into **Power BI Desktop** using the DAX formulas in [`powerbi/DAX_Measures.md`](powerbi/DAX_Measures.md).
