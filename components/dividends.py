"""components/dividends.py – Dividend income & tax summary section."""

import pandas as pd
import plotly.graph_objects as go
from dash import html, dash_table
import dash_bootstrap_components as dbc
from analytics import dividend_summary, dividend_tds_summary, dividend_tax_estimate


def _fmt_inr(val: float) -> str:
    return f"₹{val:,.2f}"


def dividend_summary_cards(div_df: pd.DataFrame) -> dbc.Row:
    summary = dividend_summary(div_df)
    tax_est = dividend_tax_estimate(div_df, slab_rate=0.30)
    tds_df = dividend_tds_summary(div_df)

    total_income = summary["total_income"]
    num_stocks = summary["num_stocks"]
    tds_due = float(tds_df["tds_amount"].sum()) if not tds_df.empty else 0.0
    est_tax = tax_est["estimated_tax"]
    balance = tax_est["balance_tax"]

    cards = [
        ("💸 Total Dividend Income", _fmt_inr(total_income), "#4fc3f7"),
        ("🏦 TDS @ 10% (due on co. > ₹5K)", _fmt_inr(tds_due), "#ffb74d"),
        ("🧾 Est. Income Tax @ 30% slab", _fmt_inr(est_tax), "#ff8a65"),
        ("⚖️ Balance Tax / Refund", _fmt_inr(balance), "#00c853" if balance <= 0 else "#ff5252"),
        ("🏢 Dividend-Paying Stocks", str(num_stocks), "#ce93d8"),
    ]

    cols = [
        dbc.Col(
            dbc.Card(
                dbc.CardBody([
                    html.P(label, className="card-label text-muted mb-1",
                           style={"fontSize": "0.80rem"}),
                    html.H5(value, style={"color": color, "fontWeight": 700}),
                ]),
                className="summary-card",
            ),
            md=True, xs=6,
        )
        for label, value, color in cards
    ]
    return dbc.Row(cols, className="g-3 mb-4", style={"flexWrap": "wrap"})


def dividend_bar_chart(div_df: pd.DataFrame) -> go.Figure:
    summary = dividend_summary(div_df)
    per_company = summary["per_company"]

    if per_company.empty:
        return go.Figure()

    df = per_company.head(25)

    fig = go.Figure(go.Bar(
        x=df["total_dividend"],
        y=df["symbol"],
        orientation="h",
        marker_color="#4fc3f7",
        text=[_fmt_inr(v) for v in df["total_dividend"]],
        textposition="outside",
    ))
    fig.update_layout(
        title="Top Dividend-Paying Stocks",
        xaxis_title="Net Dividend Received (₹)",
        yaxis={"categoryorder": "total ascending"},
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=max(300, min(600, len(df) * 28 + 80)),
        margin={"t": 40, "b": 40, "l": 120, "r": 80},
    )
    return fig


def dividend_monthly_chart(div_df: pd.DataFrame) -> go.Figure:
    summary = dividend_summary(div_df)
    monthly = summary["monthly"]

    if monthly.empty:
        return go.Figure()

    months = [str(m) for m in monthly["month"]]
    values = monthly["total_dividend"].tolist()

    fig = go.Figure(go.Bar(
        x=months,
        y=values,
        marker_color="#a5d6a7",
        text=[_fmt_inr(v) for v in values],
        textposition="outside",
    ))
    fig.update_layout(
        title="Monthly Dividend Income",
        xaxis_title="Month",
        yaxis_title="Net Dividend (₹)",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=320,
        margin={"t": 40, "b": 60, "l": 60, "r": 20},
    )
    return fig


def dividend_tds_table(div_df: pd.DataFrame) -> dash_table.DataTable:
    tds_df = dividend_tds_summary(div_df)

    if tds_df.empty:
        return html.P("No dividend data available.", className="text-muted")

    display = tds_df.copy()
    display["total_dividend"] = display["total_dividend"].map(lambda v: f"₹{v:,.2f}")
    display["tds_applicable"] = display["tds_applicable"].map({True: "✅ Yes", False: "❌ No"})
    display["tds_amount"] = display["tds_amount"].map(lambda v: f"₹{v:,.2f}")
    display.rename(columns={
        "symbol": "Symbol",
        "total_dividend": "Total Dividend",
        "tds_applicable": "TDS Applicable?",
        "tds_amount": "TDS Amount (10%)",
    }, inplace=True)

    return dash_table.DataTable(
        data=display.to_dict("records"),
        columns=[{"name": c, "id": c} for c in display.columns],
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#2d2d2d",
            "color": "#e0e0e0",
            "fontWeight": "bold",
        },
        style_cell={
            "backgroundColor": "#1e1e1e",
            "color": "#e0e0e0",
            "padding": "8px 12px",
            "border": "1px solid #444",
        },
        style_data_conditional=[
            {
                "if": {"filter_query": '{TDS Applicable?} = "✅ Yes"'},
                "color": "#ffb74d",
                "fontWeight": "bold",
            }
        ],
        page_size=20,
        sort_action="native",
    )


def dividend_section(div_df: pd.DataFrame) -> html.Div:
    from dash import dcc
    return html.Div([
        html.H4("💸 Dividend Income & Tax Summary", className="section-title"),

        dbc.Alert([
            html.Strong("ℹ️ Indian Tax Rules: "),
            "Dividends are taxed as 'Income from Other Sources' at your applicable slab rate. "
            "Companies deduct TDS @ 10% if total dividends paid to you exceed ₹5,000 per FY. "
            "The tax card below assumes the 30% slab (highest); adjust if your slab is lower.",
        ], color="info", className="mb-4 small"),

        dividend_summary_cards(div_df),

        dbc.Row([
            dbc.Col(dcc.Graph(figure=dividend_bar_chart(div_df)), md=6),
            dbc.Col(dcc.Graph(figure=dividend_monthly_chart(div_df)), md=6),
        ], className="g-3 mb-4"),

        html.H5("🏦 Company-wise TDS Breakdown", className="section-title mt-2"),
        dbc.Alert(
            "TDS of 10% is deducted by the company when dividends exceed ₹5,000 in a financial year. "
            "You can claim credit for TDS paid in your ITR.",
            color="secondary", className="mb-2 small",
        ),
        dividend_tds_table(div_df),
    ], className="section-block")
