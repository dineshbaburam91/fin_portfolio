"""components/trades.py – Trade history table and monthly buy/sell frequency chart."""

import pandas as pd
import plotly.graph_objects as go
from dash import html, dash_table, dcc
import dash_bootstrap_components as dbc
from analytics import monthly_trade_frequency


def trade_frequency_chart(tradebook_df: pd.DataFrame) -> go.Figure:
    freq = monthly_trade_frequency(tradebook_df)

    if freq.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="BUY",
        x=freq["month"],
        y=freq.get("BUY", 0),
        marker_color="#4fc3f7",
    ))
    fig.add_trace(go.Bar(
        name="SELL",
        x=freq["month"],
        y=freq.get("SELL", 0),
        marker_color="#ef9a9a",
    ))

    fig.update_layout(
        barmode="group",
        title="Monthly Trade Frequency",
        xaxis_title="Month",
        yaxis_title="Number of Trades",
        legend=dict(orientation="h", y=1.1),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=50, b=80),
        xaxis=dict(tickangle=-40),
    )
    return fig


def trade_volume_chart(tradebook_df: pd.DataFrame) -> go.Figure:
    """Monthly traded value (quantity × price) by buy/sell."""
    if tradebook_df is None or tradebook_df.empty:
        return go.Figure()

    df = tradebook_df.copy()
    df["value"] = df["quantity"] * df["price"]
    df["month"] = df["trade_date"].dt.to_period("M").astype(str)

    vol = (
        df.groupby(["month", "trade_type"])["value"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("BUY", "SELL"):
        if col not in vol.columns:
            vol[col] = 0.0

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="BUY Volume",
        x=vol["month"],
        y=vol.get("BUY", 0),
        marker_color="#4db6ac",
    ))
    fig.add_trace(go.Bar(
        name="SELL Volume",
        x=vol["month"],
        y=vol.get("SELL", 0),
        marker_color="#ef9a9a",
    ))

    fig.update_layout(
        barmode="group",
        title="Monthly Trade Volume (₹)",
        xaxis_title="Month",
        yaxis_title="Volume (₹)",
        legend=dict(orientation="h", y=1.1),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=50, b=80),
        xaxis=dict(tickangle=-40),
    )
    return fig


def trades_table(tradebook_df: pd.DataFrame) -> dash_table.DataTable:
    if tradebook_df is None or tradebook_df.empty:
        return html.Div("No tradebook data.", className="text-muted")

    display_cols = [c for c in
                    ["trade_date", "symbol", "trade_type", "quantity", "price", "exchange"]
                    if c in tradebook_df.columns]

    df = tradebook_df[display_cols].copy()
    if "trade_date" in df.columns:
        df["trade_date"] = df["trade_date"].dt.strftime("%d-%b-%Y")
    if "price" in df.columns:
        df["price"] = df["price"].round(2)

    col_labels = {
        "trade_date": "Date", "symbol": "Symbol", "trade_type": "Type",
        "quantity": "Qty", "price": "Price (₹)", "exchange": "Exchange",
    }
    columns = [{"name": col_labels.get(c, c), "id": c} for c in display_cols]

    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=columns,
        sort_action="native",
        filter_action="native",
        page_size=20,
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#1e1e2e", "color": "#cdd6f4", "fontWeight": "bold"},
        style_cell={"backgroundColor": "#181825", "color": "#cdd6f4",
                    "border": "1px solid #313244", "textAlign": "right",
                    "padding": "8px 12px"},
        style_cell_conditional=[
            {"if": {"column_id": "symbol"}, "textAlign": "left"},
            {"if": {"column_id": "trade_type"}, "textAlign": "center"},
        ],
        style_data_conditional=[
            {"if": {"filter_query": '{trade_type} = "BUY"', "column_id": "trade_type"},
             "color": "#4fc3f7"},
            {"if": {"filter_query": '{trade_type} = "SELL"', "column_id": "trade_type"},
             "color": "#ef9a9a"},
        ],
    )


def trades_section() -> html.Div:
    return html.Div([
        html.H4("🔄 Trade History", className="section-title"),
        dbc.Row([
            dbc.Col(dcc.Graph(id="trades-freq-chart"), md=6),
            dbc.Col(dcc.Graph(id="trades-vol-chart"), md=6),
        ], className="g-3 mb-4"),
        html.Div(id="trades-table-container"),
    ], className="section-block")
