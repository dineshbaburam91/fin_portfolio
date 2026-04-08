"""components/holdings.py – Holdings table and invested vs current value chart."""

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from dash import html, dash_table
import dash_bootstrap_components as dbc
from analytics import portfolio_summary


def _fmt_inr(val: float) -> str:
    """Format a number as Indian Rupees string."""
    try:
        return f"₹{val:,.2f}"
    except Exception:
        return "₹0.00"


def _pnl_color(val: float) -> str:
    return "#00c853" if val >= 0 else "#ff5252"


def summary_cards(holdings_df: pd.DataFrame) -> dbc.Row:
    stats = portfolio_summary(holdings_df)
    if not stats:
        return html.Div("No holdings data loaded.", className="text-muted")

    pnl = stats["unrealized_pnl"]
    pnl_pct = stats["unrealized_pnl_pct"]
    color = _pnl_color(pnl)

    cards = [
        ("Total Invested", _fmt_inr(stats["invested"]), "#4fc3f7"),
        ("Current Value", _fmt_inr(stats["current"]), "#4db6ac"),
        ("Unrealized P&L", f"{_fmt_inr(pnl)} ({pnl_pct:+.2f}%)", color),
        ("Stocks Held", str(stats["num_stocks"]), "#ce93d8"),
    ]

    cols = [
        dbc.Col(
            dbc.Card(
                dbc.CardBody([
                    html.P(label, className="card-label text-muted mb-1"),
                    html.H5(value, style={"color": col, "fontWeight": 700}),
                ]),
                className="summary-card",
            ),
            md=3, xs=6,
        )
        for label, value, col in cards
    ]
    return dbc.Row(cols, className="g-3 mb-4")


def holdings_bar_chart(holdings_df: pd.DataFrame) -> go.Figure:
    if holdings_df is None or holdings_df.empty:
        return go.Figure()

    df = holdings_df.sort_values("current_value", ascending=False).head(20)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Invested",
        x=df["symbol"],
        y=df["invested_value"],
        marker_color="#4fc3f7",
        opacity=0.85,
    ))
    fig.add_trace(go.Bar(
        name="Current Value",
        x=df["symbol"],
        y=df["current_value"],
        marker_color="#4db6ac",
        opacity=0.85,
    ))

    fig.update_layout(
        barmode="group",
        title="Top 20 Holdings: Invested vs Current Value",
        xaxis_title="Stock",
        yaxis_title="Value (₹)",
        legend=dict(orientation="h", y=1.1),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=50, b=80),
        xaxis=dict(tickangle=-40),
    )
    return fig


def holdings_table(holdings_df: pd.DataFrame) -> dash_table.DataTable:
    if holdings_df is None or holdings_df.empty:
        return html.Div("No holdings data.", className="text-muted")

    display_cols = [c for c in
                    ["symbol", "quantity", "avg_price", "ltp",
                     "invested_value", "current_value",
                     "unrealized_pnl", "unrealized_pnl_pct"]
                    if c in holdings_df.columns]

    df = holdings_df[display_cols].copy()
    col_map = {
        "symbol": "Symbol", "quantity": "Qty",
        "avg_price": "Avg Price", "ltp": "LTP",
        "invested_value": "Invested (₹)", "current_value": "Current (₹)",
        "unrealized_pnl": "P&L (₹)", "unrealized_pnl_pct": "P&L %",
    }

    for col in ("avg_price", "ltp", "invested_value", "current_value", "unrealized_pnl"):
        if col in df.columns:
            df[col] = df[col].round(2)
    if "unrealized_pnl_pct" in df.columns:
        df["unrealized_pnl_pct"] = df["unrealized_pnl_pct"].round(2)

    columns = [{"name": col_map.get(c, c), "id": c} for c in display_cols]

    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=columns,
        sort_action="native",
        filter_action="native",
        page_size=15,
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#1e1e2e", "color": "#cdd6f4", "fontWeight": "bold"},
        style_cell={"backgroundColor": "#181825", "color": "#cdd6f4",
                    "border": "1px solid #313244", "textAlign": "right",
                    "padding": "8px 12px"},
        style_cell_conditional=[{"if": {"column_id": "symbol"}, "textAlign": "left"}],
        style_data_conditional=[
            {"if": {"filter_query": "{unrealized_pnl} > 0", "column_id": "unrealized_pnl"},
             "color": "#00c853"},
            {"if": {"filter_query": "{unrealized_pnl} < 0", "column_id": "unrealized_pnl"},
             "color": "#ff5252"},
            {"if": {"filter_query": "{unrealized_pnl_pct} > 0", "column_id": "unrealized_pnl_pct"},
             "color": "#00c853"},
            {"if": {"filter_query": "{unrealized_pnl_pct} < 0", "column_id": "unrealized_pnl_pct"},
             "color": "#ff5252"},
        ],
    )


def holdings_section(holdings_df: pd.DataFrame) -> html.Div:
    return html.Div([
        html.H4("📈 Portfolio Holdings", className="section-title"),
        summary_cards(holdings_df),
        html.Div(id="holdings-chart-container"),
        html.Div(id="holdings-table-container", className="mt-4"),
    ], className="section-block")
