"""
03_run_sql_and_dashboard.py
Executes all analytical SQL queries against SQLite (data/ecommerce.db),
exports result tables to outputs/, generates an interactive Plotly HTML
executive dashboard (dashboard/executive_dashboard.html), and builds a crisp
vector dashboard preview (assets/executive_dashboard.svg) for GitHub README.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "ecommerce.db"
SQL_DIR = BASE_DIR / "sql"
OUT_DIR = BASE_DIR / "outputs"
DASH_DIR = BASE_DIR / "dashboard"
ASSETS_DIR = BASE_DIR / "assets"


def run_sql_statements(conn: sqlite3.Connection, sql_file: Path) -> list[pd.DataFrame]:
    raw_sql = sql_file.read_text(encoding="utf-8")
    statements = [s.strip() for s in raw_sql.split(";") if s.strip() and not s.strip().startswith("--") or "SELECT" in s.upper()]
    results = []
    for stmt in statements:
        lines = [ln for ln in stmt.splitlines() if not ln.strip().startswith("--")]
        cleaned = "\n".join(lines).strip()
        if cleaned:
            results.append(pd.read_sql_query(cleaned, conn))
    return results


def build_plotly_dashboard(
    monthly_df: pd.DataFrame,
    cat_df: pd.DataFrame,
    rfm_df: pd.DataFrame,
    channel_df: pd.DataFrame,
    out_html: Path,
) -> None:
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "Monthly Net Revenue Trend (USD)",
            "Net Revenue & Return Rate by Category",
            "RFM Customer Segments — Revenue Share",
            "Acquisition Channel Repeat Rate vs. 90-Day Churn %",
        ),
        specs=[
            [{"type": "scatter"}, {"secondary_y": True}],
            [{"type": "bar"}, {"type": "bar"}],
        ],
        vertical_spacing=0.16,
        horizontal_spacing=0.12,
    )

    # 1. Monthly Revenue Line
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["net_revenue"],
            mode="lines+markers",
            name="Net Revenue ($)",
            line=dict(color="#2563EB", width=3),
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.10)",
        ),
        row=1,
        col=1,
    )

    # 2. Category Revenue + Return Rate
    fig.add_trace(
        go.Bar(
            x=cat_df["category"],
            y=cat_df["net_revenue"],
            name="Net Revenue ($)",
            marker_color="#0F766E",
        ),
        row=1,
        col=2,
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=cat_df["category"],
            y=cat_df["return_rate_pct"],
            name="Return Rate (%)",
            mode="lines+markers",
            line=dict(color="#DC2626", width=2.5),
            marker=dict(size=8),
        ),
        row=1,
        col=2,
        secondary_y=True,
    )

    # 3. RFM Revenue Breakdown
    rfm_colors = {
        "Champions": "#059669",
        "Loyal Customers": "#2563EB",
        "Potential Loyalists": "#0891B2",
        "At Risk": "#D97706",
        "Hibernating High-Value": "#DC2626",
        "New / Recent Buyers": "#7C3AED",
        "Lost / Low Engagement": "#64748B",
    }
    fig.add_trace(
        go.Bar(
            x=rfm_df["rfm_segment"],
            y=rfm_df["total_revenue_usd"],
            text=[f"{p:.1f}%" for p in rfm_df["revenue_share_pct"]],
            textposition="outside",
            name="Segment Revenue ($)",
            marker_color=[rfm_colors.get(s, "#334155") for s in rfm_df["rfm_segment"]],
        ),
        row=2,
        col=1,
    )

    # 4. Channel Repeat vs Churn
    fig.add_trace(
        go.Bar(
            x=channel_df["acquisition_channel"],
            y=channel_df["repeat_rate_pct"],
            name="Repeat Rate (%)",
            marker_color="#10B981",
        ),
        row=2,
        col=2,
    )
    fig.add_trace(
        go.Bar(
            x=channel_df["acquisition_channel"],
            y=channel_df["churn_rate_90d_pct"],
            name="90-Day Churn (%)",
            marker_color="#EF4444",
        ),
        row=2,
        col=2,
    )

    fig.update_layout(
        title_text="E-Commerce Sales, RFM Segmentation & Customer Retention Executive Dashboard",
        title_font=dict(size=20, color="#0F172A"),
        template="plotly_white",
        height=820,
        barmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=-0.14, xanchor="center", x=0.5),
    )
    fig.update_yaxes(title_text="Net Revenue ($)", row=1, col=2, secondary_y=False)
    fig.update_yaxes(title_text="Return Rate (%)", row=1, col=2, secondary_y=True)

    out_html.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(out_html), include_plotlyjs="cdn")


def build_executive_svg(
    summary: dict,
    monthly_df: pd.DataFrame,
    cat_df: pd.DataFrame,
    rfm_df: pd.DataFrame,
    out_svg: Path,
) -> None:
    """Render a crisp 1-page Executive Dashboard SVG preview directly from SQL outputs."""
    # Sparkline / Trend coordinates for 24 months
    vals = monthly_df["net_revenue"].tolist()
    min_v, max_v = min(vals) * 0.85, max(vals) * 1.05
    pts = []
    for idx, val in enumerate(vals):
        x = 48 + idx * (410 / max(len(vals) - 1, 1))
        y = 330 - ((val - min_v) / max(max_v - min_v, 1)) * 115
        pts.append(f"{x:.1f},{y:.1f}")
    poly_pts = " ".join(pts)
    area_pts = f"48,330 {poly_pts} 458,330"

    # Category horizontal bars
    max_cat = float(cat_df["net_revenue"].max())
    cat_bars = []
    for idx, row in cat_df.iterrows():
        y = 210 + idx * 32
        w = int((row["net_revenue"] / max_cat) * 215)
        ret = row["return_rate_pct"]
        ret_color = "#DC2626" if ret >= 12 else "#059669"
        cat_bars.append(
            f'<text x="515" y="{y + 14}" font-size="11" font-weight="600" fill="#1E293B">{row["category"][:18]}</text>'
            f'<rect x="645" y="{y}" width="{w}" height="18" rx="4" fill="#0F766E" />'
            f'<text x="{652 + w}" y="{y + 13}" font-size="10.5" fill="#334155">${row["net_revenue"]/1000:.0f}K</text>'
            f'<text x="908" y="{y + 13}" text-anchor="end" font-size="10.5" font-weight="700" fill="{ret_color}">{ret:.1f}% ret</text>'
        )

    # RFM Segment bars at bottom
    max_rfm = float(rfm_df["total_revenue_usd"].max())
    seg_colors = {
        "Champions": "#059669",
        "Loyal Customers": "#2563EB",
        "Potential Loyalists": "#0891B2",
        "At Risk": "#D97706",
        "Hibernating High-Value": "#DC2626",
        "New / Recent Buyers": "#7C3AED",
        "Lost / Low Engagement": "#64748B",
    }
    rfm_bars = []
    for idx, row in rfm_df.head(6).iterrows():
        x = 46 + idx * 148
        h = int((row["total_revenue_usd"] / max_rfm) * 105)
        y = 515 - h
        seg = row["rfm_segment"]
        col = seg_colors.get(seg, "#334155")
        short_label = seg.replace(" Customers", "").replace(" High-Value", "").replace(" / Low Engagement", "")
        rfm_bars.append(
            f'<rect x="{x}" y="{y}" width="92" height="{h}" rx="5" fill="{col}" />'
            f'<text x="{x + 46}" y="{y - 6}" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">${row["total_revenue_usd"]/1000:.0f}K ({row["revenue_share_pct"]:.0f}%)</text>'
            f'<text x="{x + 46}" y="532" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{short_label}</text>'
            f'<text x="{x + 46}" y="546" text-anchor="middle" font-size="9.5" fill="#64748B">{int(row["customer_count"])} customers</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="575" viewBox="0 0 960 575" font-family="Segoe UI, -apple-system, Arial, sans-serif">
  <rect width="960" height="575" rx="14" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.5" />
  <rect width="960" height="68" rx="14" fill="#0F172A" />
  <rect y="50" width="960" height="18" fill="#0F172A" />
  <text x="32" y="33" font-size="20" font-weight="700" fill="#FFFFFF">E-Commerce Sales &amp; Customer Retention — Executive Dashboard</text>
  <text x="32" y="53" font-size="12" fill="#94A3B8">SQL (SQLite CTEs &amp; Window Functions) | Python (Pandas ETL) | Power BI Star Schema &amp; RFM Analysis (2024–2025)</text>

  <!-- 4 Top KPI Cards -->
  <rect x="32" y="84" width="212" height="72" rx="10" fill="#EFF6FF" stroke="#BFDBFE" />
  <text x="48" y="106" font-size="10.5" font-weight="700" fill="#1D4ED8">NET REVENUE (DELIVERED)</text>
  <text x="48" y="136" font-size="24" font-weight="800" fill="#0F172A">${summary["total_net_revenue"]/1e6:.2f}M</text>
  <text x="148" y="136" font-size="10.5" fill="#475569">{summary["gross_margin_pct"]:.1f}% margin</text>

  <rect x="260" y="84" width="212" height="72" rx="10" fill="#ECFDF5" stroke="#A7F3D0" />
  <text x="276" y="106" font-size="10.5" font-weight="700" fill="#047857">REPEAT CUSTOMER RATE</text>
  <text x="276" y="136" font-size="24" font-weight="800" fill="#0F172A">{summary["repeat_customer_rate_pct"]:.1f}%</text>
  <text x="362" y="136" font-size="10.5" fill="#475569">{summary["active_buyers"]:,} buyers</text>

  <rect x="488" y="84" width="212" height="72" rx="10" fill="#FEF3C7" stroke="#FDE68A" />
  <text x="504" y="106" font-size="10.5" font-weight="700" fill="#B45309">AT-RISK &amp; HIBERNATING REV</text>
  <text x="504" y="136" font-size="24" font-weight="800" fill="#0F172A">${summary["at_risk_revenue"]/1000:.0f}K</text>
  <text x="590" y="136" font-size="10.5" fill="#475569">win-back target</text>

  <rect x="716" y="84" width="212" height="72" rx="10" fill="#FEF2F2" stroke="#FECACA" />
  <text x="732" y="106" font-size="10.5" font-weight="700" fill="#B91C1C">OVERALL RETURN RATE</text>
  <text x="732" y="136" font-size="24" font-weight="800" fill="#0F172A">{summary["overall_return_rate_pct"]:.1f}%</text>
  <text x="808" y="136" font-size="10.5" fill="#475569">Apparel: {summary["apparel_return_rate_pct"]:.1f}%</text>

  <!-- Mid-Left: Monthly Revenue Trend -->
  <text x="40" y="186" font-size="13.5" font-weight="700" fill="#0F172A">Monthly Net Revenue Trend (Jan 2024 – Dec 2025)</text>
  <line x1="48" y1="330" x2="462" y2="330" stroke="#CBD5E1" stroke-width="1.2" />
  <polygon points="{area_pts}" fill="#2563EB" opacity="0.12" />
  <polyline points="{poly_pts}" fill="none" stroke="#2563EB" stroke-width="2.6" />
  <text x="48" y="348" font-size="10" fill="#64748B">2024-01</text>
  <text x="242" y="348" font-size="10" fill="#64748B">2025-01</text>
  <text x="424" y="348" font-size="10" fill="#64748B">2025-12</text>

  <!-- Mid-Right: Category Performance -->
  <line x1="490" y1="172" x2="490" y2="375" stroke="#E2E8F0" stroke-width="1" />
  <text x="515" y="186" font-size="13.5" font-weight="700" fill="#0F172A">Category Net Revenue &amp; Return Rate</text>
  {"".join(cat_bars)}

  <!-- Bottom: RFM Revenue Share -->
  <line x1="32" y1="382" x2="928" y2="382" stroke="#E2E8F0" stroke-width="1" />
  <text x="40" y="404" font-size="13.5" font-weight="700" fill="#0F172A">RFM Customer Segmentation — Revenue Contribution &amp; Customer Count</text>
  <line x1="40" y1="515" x2="920" y2="515" stroke="#CBD5E1" stroke-width="1.2" />
  {"".join(rfm_bars)}
</svg>
"""
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text(svg, encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        audit_dfs = run_sql_statements(conn, SQL_DIR / "01_data_quality_audit.sql")
        rev_dfs = run_sql_statements(conn, SQL_DIR / "02_revenue_and_category_analysis.sql")
        rfm_dfs = run_sql_statements(conn, SQL_DIR / "03_rfm_customer_segmentation.sql")
        cohort_dfs = run_sql_statements(conn, SQL_DIR / "04_cohort_retention_and_churn.sql")

    status_df = audit_dfs[1]
    monthly_df = rev_dfs[0]
    cat_df = rev_dfs[1]
    rfm_df = rfm_dfs[0]
    channel_df = cohort_dfs[0]
    cohort_df = cohort_dfs[1]

    status_df.to_csv(OUT_DIR / "order_status_summary.csv", index=False)
    monthly_df.to_csv(OUT_DIR / "monthly_revenue_trend.csv", index=False)
    cat_df.to_csv(OUT_DIR / "category_performance.csv", index=False)
    rfm_df.to_csv(OUT_DIR / "rfm_segments.csv", index=False)
    channel_df.to_csv(OUT_DIR / "channel_retention_churn.csv", index=False)
    cohort_df.to_csv(OUT_DIR / "quarterly_cohort_retention.csv", index=False)

    total_net_rev = float(monthly_df["net_revenue"].sum())
    total_profit = float(monthly_df["gross_profit"].sum())
    total_orders = int(status_df["order_count"].sum())
    returned_orders = int(status_df.loc[status_df["order_status"] == "Returned", "order_count"].sum())
    apparel_ret = float(cat_df.loc[cat_df["category"] == "Apparel", "return_rate_pct"].iloc[0])
    active_buyers = int(channel_df["active_buyers"].sum())
    repeat_buyers = int(channel_df["repeat_buyers"].sum())
    at_risk_rev = float(
        rfm_df.loc[rfm_df["rfm_segment"].isin(["At Risk", "Hibernating High-Value"]), "total_revenue_usd"].sum()
    )
    champ_loyal_share = float(
        rfm_df.loc[rfm_df["rfm_segment"].isin(["Champions", "Loyal Customers"]), "revenue_share_pct"].sum()
    )
    champ_loyal_cust_share = float(
        rfm_df.loc[rfm_df["rfm_segment"].isin(["Champions", "Loyal Customers"]), "customer_share_pct"].sum()
    )

    summary = {
        "total_orders": total_orders,
        "active_buyers": active_buyers,
        "total_net_revenue": round(total_net_rev, 2),
        "total_gross_profit": round(total_profit, 2),
        "gross_margin_pct": round((total_profit / total_net_rev) * 100, 1),
        "repeat_customer_rate_pct": round((repeat_buyers / active_buyers) * 100, 1),
        "overall_return_rate_pct": round((returned_orders / total_orders) * 100, 1),
        "apparel_return_rate_pct": apparel_ret,
        "at_risk_revenue": round(at_risk_rev, 2),
        "champions_loyal_rev_share_pct": round(champ_loyal_share, 1),
        "champions_loyal_cust_share_pct": round(champ_loyal_cust_share, 1),
    }

    (OUT_DIR / "executive_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    build_plotly_dashboard(monthly_df, cat_df, rfm_df, channel_df, DASH_DIR / "executive_dashboard.html")
    build_executive_svg(summary, monthly_df, cat_df, rfm_df, ASSETS_DIR / "executive_dashboard.svg")

    print("SQL execution & dashboard generation completed!")
    print(json.dumps(summary, indent=2))
    print("\nRFM Segments:\n", rfm_df.to_string(index=False))
    print("\nCategory Performance:\n", cat_df.to_string(index=False))


if __name__ == "__main__":
    main()
