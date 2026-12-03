# Power BI Data Model & DAX Measures Guide

This guide enables loading the pre-cleaned Star Schema tables in `powerbi/data/` directly into **Power BI Desktop** to build a 1-page Executive Sales & Customer Retention Dashboard.

## 1. Star Schema Data Model

```mermaid
erDiagram
    dim_date ||--o{ fact_orders : "date_key -> order_date"
    dim_customers ||--o{ fact_orders : "customer_id"
    dim_products ||--o{ fact_orders : "product_id"

    fact_orders {
        string order_id PK
        date order_date FK
        string customer_id FK
        string product_id FK
        int quantity
        float gross_revenue
        float net_revenue
        float gross_profit
        string order_status
    }
    dim_customers {
        string customer_id PK
        date signup_date
        string region
        string acquisition_channel
    }
    dim_products {
        string product_id PK
        string product_name
        string category
        float unit_price
        float unit_cost
    }
    dim_date {
        date date_key PK
        int year
        string quarter
        string year_month
    }
```

---

## 2. Core DAX Measures

```dax
// Revenue & Profitability
Gross Revenue = SUM(fact_orders[gross_revenue])

Net Revenue = SUM(fact_orders[net_revenue])

Gross Profit = SUM(fact_orders[gross_profit])

Gross Margin % = DIVIDE([Gross Profit], [Net Revenue], 0)

Delivered Orders =
CALCULATE(
    DISTINCTCOUNT(fact_orders[order_id]),
    fact_orders[order_status] = "Delivered"
)

Average Order Value (AOV) = DIVIDE([Net Revenue], [Delivered Orders], 0)

// Time Intelligence (MoM Growth)
Prior Month Net Revenue =
CALCULATE(
    [Net Revenue],
    DATEADD(dim_date[date_key], -1, MONTH)
)

MoM Revenue Growth % =
DIVIDE([Net Revenue] - [Prior Month Net Revenue], [Prior Month Net Revenue], 0)

// Return Risk
Return Rate % =
DIVIDE(
    CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = "Returned"),
    DISTINCTCOUNT(fact_orders[order_id]),
    0
)

// Customer Retention & Churn Risk
Active Buyers =
CALCULATE(
    DISTINCTCOUNT(fact_orders[customer_id]),
    fact_orders[order_status] = "Delivered"
)

Repeat Buyers =
COUNTROWS(
    FILTER(
        VALUES(fact_orders[customer_id]),
        CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = "Delivered") >= 2
    )
)

Repeat Purchase Rate % = DIVIDE([Repeat Buyers], [Active Buyers], 0)

Customer Lifetime Value (CLV) = DIVIDE([Net Revenue], [Active Buyers], 0)
```

---

## 3. Recommended 1-Page Executive Dashboard Layout
- **Top KPI Ribbon:** `Net Revenue`, `Gross Margin %`, `Repeat Purchase Rate %`, `Return Rate %`, `Average Order Value`
- **Middle Left:** Area/Line chart — `Net Revenue` by `dim_date[year_month]` with YoY / MoM tooltip
- **Middle Right:** Combo Bar + Line chart — `Net Revenue` (bars) & `Return Rate %` (line) by `dim_products[category]`
- **Bottom Left:** Clustered Bar chart — Revenue & Customer Share by RFM Segment (imported from `outputs/rfm_segments.csv`)
- **Bottom Right:** Slicers for `Year`, `Region`, `Acquisition Channel`, and `Product Category`
