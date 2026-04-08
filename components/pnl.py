"""components/pnl.py – Realized P&L section with STCG/LTCG breakdown and profit analysis."""

import pandas as pd
import plotly.graph_objects as go
from dash import html, dash_table, dcc
import dash_bootstrap_components as dbc
from analytics import (
    stcg_ltcg_summary, fy_pnl_breakdown,
    ltcg_harvest_candidates, unrealized_stcg_at_risk,
    stcg_offset_candidates, tax_efficiency_score,
)


def _fmt_inr(val: float) -> str:
    return f"₹{val:,.2f}"


def _color(val: float) -> str:
    return "#00c853" if val >= 0 else "#ff5252"


def pnl_summary_cards(pnl_df: pd.DataFrame) -> dbc.Row:
    result = stcg_ltcg_summary(pnl_df)

    cards = [
        ("Total Realized P&L", _fmt_inr(result["total_realized"]),
         _color(result["total_realized"])),
        ("Short-Term (STCG)", _fmt_inr(result["stcg"]), _color(result["stcg"])),
        ("Long-Term (LTCG)", _fmt_inr(result["ltcg"]), _color(result["ltcg"])),
        ("Est. STCG Tax @15%",
         _fmt_inr(max(0, result["stcg"]) * 0.15), "#ffb74d"),
        ("Est. LTCG Tax @10%",
         _fmt_inr(max(0, result["ltcg"] - 100000) * 0.10), "#ffb74d"),
    ]

    cols = [
        dbc.Col(
            dbc.Card(
                dbc.CardBody([
                    html.P(label, className="card-label text-muted mb-1", style={"fontSize": "0.82rem"}),
                    html.H5(value, style={"color": col, "fontWeight": 700}),
                ]),
                className="summary-card",
            ),
            md=True, xs=6,
        )
        for label, value, col in cards
    ]
    return dbc.Row(cols, className="g-3 mb-4", style={"flexWrap": "wrap"})


def pnl_bar_chart(pnl_df: pd.DataFrame) -> go.Figure:
    result = stcg_ltcg_summary(pnl_df)
    by_stock = result["by_stock"]

    if by_stock.empty:
        return go.Figure()

    df = by_stock.sort_values("total", ascending=False).head(25)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="STCG",
        x=df["symbol"],
        y=df.get("STCG", 0),
        marker_color="#ffa726",
    ))
    fig.add_trace(go.Bar(
        name="LTCG",
        x=df["symbol"],
        y=df.get("LTCG", 0),
        marker_color="#ab47bc",
    ))
    fig.add_trace(go.Bar(
        name="Total",
        x=df["symbol"],
        y=df["total"],
        marker_color=["#00c853" if v >= 0 else "#ff5252" for v in df["total"]],
        visible="legendonly",
    ))

    fig.update_layout(
        barmode="group",
        title="Realized P&L by Stock (Top 25)",
        xaxis_title="Stock",
        yaxis_title="P&L (₹)",
        legend=dict(orientation="h", y=1.1),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=50, b=90),
        xaxis=dict(tickangle=-40),
    )
    return fig


def pnl_pie_chart(pnl_df: pd.DataFrame) -> go.Figure:
    result = stcg_ltcg_summary(pnl_df)
    ts = result["tax_type_series"]

    if ts.empty:
        return go.Figure()

    # Only positive gains make sense for a pie
    ts_pos = ts[ts["realized_pnl"] > 0]
    if ts_pos.empty:
        ts_pos = ts.copy()
        ts_pos["realized_pnl"] = ts_pos["realized_pnl"].abs()

    fig = go.Figure(go.Pie(
        labels=ts_pos["tax_type"],
        values=ts_pos["realized_pnl"],
        marker_colors=["#ffa726", "#ab47bc"],
        hole=0.45,
    ))
    fig.update_layout(
        title="STCG vs LTCG Split",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=50),
    )
    return fig


def pnl_table(pnl_df: pd.DataFrame) -> dash_table.DataTable:
    if pnl_df is None or pnl_df.empty:
        return html.Div("No P&L data.", className="text-muted")

    display_cols = [c for c in
                    ["symbol", "buy_date", "sell_date", "quantity",
                     "buy_price", "sell_price", "buy_value", "sell_value",
                     "realized_pnl", "holding_days", "tax_type"]
                    if c in pnl_df.columns]

    df = pnl_df[display_cols].copy()
    for col in ("buy_date", "sell_date"):
        if col in df.columns:
            df[col] = df[col].dt.strftime("%d-%b-%Y")

    for col in ("buy_price", "sell_price", "buy_value", "sell_value", "realized_pnl"):
        if col in df.columns:
            df[col] = df[col].round(2)

    col_labels = {
        "symbol": "Symbol", "buy_date": "Buy Date", "sell_date": "Sell Date",
        "quantity": "Qty", "buy_price": "Buy ₹", "sell_price": "Sell ₹",
        "buy_value": "Buy Value", "sell_value": "Sell Value",
        "realized_pnl": "P&L (₹)", "holding_days": "Days Held", "tax_type": "Type",
    }

    columns = [{"name": col_labels.get(c, c), "id": c} for c in display_cols]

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
        style_cell_conditional=[
            {"if": {"column_id": "symbol"}, "textAlign": "left"},
            {"if": {"column_id": "tax_type"}, "textAlign": "center"},
        ],
        style_data_conditional=[
            {"if": {"filter_query": "{realized_pnl} > 0", "column_id": "realized_pnl"},
             "color": "#00c853"},
            {"if": {"filter_query": "{realized_pnl} < 0", "column_id": "realized_pnl"},
             "color": "#ff5252"},
            {"if": {"filter_query": '{tax_type} = "LTCG"', "column_id": "tax_type"},
             "color": "#ab47bc"},
            {"if": {"filter_query": '{tax_type} = "STCG"', "column_id": "tax_type"},
             "color": "#ffa726"},
        ],
    )


def pnl_section(pnl_df: pd.DataFrame) -> html.Div:
    return html.Div([
        html.H4("💰 Realized P&L", className="section-title"),
        html.Div(id="pnl-cards-container"),
        dbc.Row([
            dbc.Col(dcc.Graph(id="pnl-bar-chart"), md=8),
            dbc.Col(dcc.Graph(id="pnl-pie-chart"), md=4),
        ], className="g-3 mb-4"),
        html.Div(id="pnl-table-container"),
    ], className="section-block")


# ---------------------------------------------------------------------------
# FY-wise STCG/LTCG trend chart
# ---------------------------------------------------------------------------

def fy_trend_chart(pnl_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart: STCG vs LTCG by Indian Financial Year."""
    df = fy_pnl_breakdown(pnl_df)
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="STCG",
        x=df["fy"],
        y=df["STCG"],
        marker_color="#ffa726",
        text=[f"₹{v:,.0f}" for v in df["STCG"]],
        textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="LTCG",
        x=df["fy"],
        y=df["LTCG"],
        marker_color="#ab47bc",
        text=[f"₹{v:,.0f}" for v in df["LTCG"]],
        textposition="outside",
    ))
    fig.add_trace(go.Scatter(
        name="Net After Tax",
        x=df["fy"],
        y=df["net_after_tax"],
        mode="lines+markers",
        line=dict(color="#4fc3f7", width=2, dash="dot"),
        marker=dict(size=8),
    ))

    fig.update_layout(
        barmode="group",
        title="Year-wise STCG vs LTCG (Indian FY)",
        xaxis_title="Financial Year",
        yaxis_title="P&L (₹)",
        legend=dict(orientation="h", y=1.12),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=60, b=60),
    )
    return fig


def fy_tax_chart(pnl_df: pd.DataFrame) -> go.Figure:
    """Stacked bar of STCG tax vs LTCG tax per FY, overlaid with effective rate line."""
    df = fy_pnl_breakdown(pnl_df)
    if df.empty:
        return go.Figure()

    eff_rate = (
        (df["stcg_tax"] + df["ltcg_tax"]) /
        df["total_realized"].replace(0, float("nan")) * 100
    ).fillna(0).round(1)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="STCG Tax @15%",
        x=df["fy"], y=df["stcg_tax"],
        marker_color="#ffa726",
    ))
    fig.add_trace(go.Bar(
        name="LTCG Tax @10%",
        x=df["fy"], y=df["ltcg_tax"],
        marker_color="#ab47bc",
    ))
    fig.add_trace(go.Scatter(
        name="Effective Tax Rate %",
        x=df["fy"], y=eff_rate,
        mode="lines+markers",
        yaxis="y2",
        line=dict(color="#ef9a9a", width=2),
        marker=dict(size=7),
    ))

    fig.update_layout(
        barmode="stack",
        title="Estimated Tax Liability per FY",
        xaxis_title="Financial Year",
        yaxis=dict(title="Tax Amount (₹)", color="#e0e0e0"),
        yaxis2=dict(title="Effective Rate %", overlaying="y", side="right",
                    color="#ef9a9a", ticksuffix="%"),
        legend=dict(orientation="h", y=1.12),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=60, b=60),
    )
    return fig


def fy_breakdown_table(pnl_df: pd.DataFrame) -> dash_table.DataTable:
    df = fy_pnl_breakdown(pnl_df)
    if df.empty:
        return html.Div("No P&L data available.", className="text-muted")

    display = df.copy()
    for col in ("STCG", "LTCG", "total_realized", "stcg_tax", "ltcg_tax", "net_after_tax"):
        if col in display.columns:
            display[col] = display[col].round(2)

    col_labels = {
        "fy": "Financial Year", "STCG": "STCG (₹)", "LTCG": "LTCG (₹)",
        "total_realized": "Total Realized (₹)", "stcg_tax": "STCG Tax (₹)",
        "ltcg_tax": "LTCG Tax (₹)", "net_after_tax": "Net After Tax (₹)",
    }
    columns = [{"name": col_labels.get(c, c), "id": c} for c in display.columns]

    return dash_table.DataTable(
        data=display.to_dict("records"),
        columns=columns,
        sort_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#1e1e2e", "color": "#cdd6f4", "fontWeight": "bold"},
        style_cell={"backgroundColor": "#181825", "color": "#cdd6f4",
                    "border": "1px solid #313244", "textAlign": "right", "padding": "8px 12px"},
        style_cell_conditional=[{"if": {"column_id": "fy"}, "textAlign": "left"}],
        style_data_conditional=[
            {"if": {"filter_query": "{net_after_tax} > 0", "column_id": "net_after_tax"},
             "color": "#00c853"},
            {"if": {"filter_query": "{net_after_tax} < 0", "column_id": "net_after_tax"},
             "color": "#ff5252"},
        ],
    )


# ---------------------------------------------------------------------------
# Tax efficiency scorecard
# ---------------------------------------------------------------------------

def tax_efficiency_cards(pnl_df: pd.DataFrame, holdings_df: pd.DataFrame,
                          tradebook_df: pd.DataFrame) -> html.Div:
    scores = tax_efficiency_score(pnl_df, holdings_df, tradebook_df)
    if not scores:
        return html.Div()

    s = scores["score"]
    score_color = "#00c853" if s >= 70 else ("#ffa726" if s >= 40 else "#ff5252")
    score_label = "Excellent" if s >= 70 else ("Moderate" if s >= 40 else "Needs Attention")

    items = [
        ("Tax Efficiency Score", f"{s}/100 — {score_label}", score_color),
        ("Effective Tax Rate", f"{scores['effective_tax_rate']:.1f}%",
         "#00c853" if scores["effective_tax_rate"] < 10 else "#ffa726"),
        ("LTCG Ratio", f"{scores['ltcg_ratio']:.1f}%",
         "#ab47bc"),
        ("Total Estimated Tax", f"₹{scores['total_tax']:,.0f}", "#ef9a9a"),
        ("Harvest Opportunities", str(scores["harvest_candidates_count"]), "#4fc3f7"),
        ("STCG-at-Risk Positions", str(scores["stcg_at_risk_count"]), "#ffa726"),
        ("Loss-Offset Candidates", str(scores["offset_candidates_count"]), "#4db6ac"),
    ]

    cols = [
        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.P(label, className="card-label text-muted mb-1",
                       style={"fontSize": "0.75rem"}),
                html.H6(value, style={"color": color, "fontWeight": 700, "margin": 0}),
            ]), className="summary-card"),
            md=True, xs=6,
        )
        for label, value, color in items
    ]
    return dbc.Row(cols, className="g-2 mb-3", style={"flexWrap": "wrap"})


# ---------------------------------------------------------------------------
# Harvest / risk / offset opportunity tables
# ---------------------------------------------------------------------------

def _opportunity_table(df: pd.DataFrame, col_labels: dict,
                        pnl_col: str = None) -> html.Div:
    if df is None or df.empty:
        return dbc.Alert("No candidates found.", color="secondary", className="mt-2")

    display = df.copy()
    for col in display.select_dtypes("number").columns:
        display[col] = display[col].round(2)
    if "earliest_buy_date" in display.columns:
        display["earliest_buy_date"] = pd.to_datetime(
            display["earliest_buy_date"]
        ).dt.strftime("%d-%b-%Y")

    columns = [{"name": col_labels.get(c, c), "id": c} for c in display.columns]

    cond = []
    if pnl_col:
        cond = [
            {"if": {"filter_query": f"{{{pnl_col}}} > 0", "column_id": pnl_col},
             "color": "#00c853"},
            {"if": {"filter_query": f"{{{pnl_col}}} < 0", "column_id": pnl_col},
             "color": "#ff5252"},
        ]

    return dash_table.DataTable(
        data=display.to_dict("records"),
        columns=columns,
        sort_action="native",
        page_size=10,
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#1e1e2e", "color": "#cdd6f4", "fontWeight": "bold"},
        style_cell={"backgroundColor": "#181825", "color": "#cdd6f4",
                    "border": "1px solid #313244", "textAlign": "right", "padding": "7px 10px",
                    "fontSize": "0.82rem"},
        style_cell_conditional=[{"if": {"column_id": "symbol"}, "textAlign": "left"}],
        style_data_conditional=cond,
    )


def harvest_table(holdings_df: pd.DataFrame, tradebook_df: pd.DataFrame) -> html.Div:
    df = ltcg_harvest_candidates(holdings_df, tradebook_df, days_window=30)
    labels = {
        "symbol": "Symbol", "quantity": "Qty", "avg_price": "Avg Cost",
        "ltp": "LTP", "earliest_buy_date": "Buy Date", "days_held": "Days Held",
        "days_to_ltcg": "Days to LTCG", "unrealized_pnl": "Unrealized P&L",
        "unrealized_pnl_pct": "P&L %", "est_stcg_tax_if_sold_now": "STCG Tax Now (₹)",
        "est_ltcg_tax_after_wait": "LTCG Tax After (₹)", "tax_saving": "Tax Saving (₹)",
    }
    return _opportunity_table(df, labels, pnl_col="unrealized_pnl")


def stcg_risk_table(holdings_df: pd.DataFrame, tradebook_df: pd.DataFrame) -> html.Div:
    df = unrealized_stcg_at_risk(holdings_df, tradebook_df)
    labels = {
        "symbol": "Symbol", "quantity": "Qty", "avg_price": "Avg Cost",
        "ltp": "LTP", "days_held": "Days Held", "tax_type": "Type",
        "unrealized_pnl": "Unrealized P&L", "unrealized_pnl_pct": "P&L %",
        "est_stcg_tax": "Est. STCG Tax (₹)",
    }
    return _opportunity_table(df, labels, pnl_col="unrealized_pnl")


def offset_table(pnl_df: pd.DataFrame, holdings_df: pd.DataFrame) -> html.Div:
    df = stcg_offset_candidates(pnl_df, holdings_df)
    labels = {
        "symbol": "Symbol", "quantity": "Qty", "avg_price": "Avg Cost",
        "ltp": "LTP", "unrealized_pnl": "Unrealized Loss",
        "unrealized_pnl_pct": "Loss %", "potential_stcg_offset": "STCG Offset (₹)",
        "stcg_tax_saved": "Tax Saved (₹)",
    }
    return _opportunity_table(df, labels, pnl_col="unrealized_pnl")

