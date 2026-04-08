"""
app.py – Main Plotly Dash application for Zerodha Portfolio Review.

Run:
    pip install -r requirements.txt
    python app.py

Then open http://localhost:8050 in your browser.
"""

import json
import pandas as pd
import plotly.graph_objects as go

import dash
from dash import dcc, html, Input, Output, State, callback_context, no_update
import dash_bootstrap_components as dbc

from parser import parse_tradebook, parse_pnl, parse_holdings, parse_dividends
from analytics import stcg_ltcg_summary, monthly_trade_frequency, stock_concentration, sector_concentration
from components.upload import upload_section
from components.holdings import (
    summary_cards, holdings_bar_chart, holdings_table, holdings_section
)
from components.pnl import (
    pnl_summary_cards, pnl_bar_chart, pnl_pie_chart, pnl_table, pnl_section,
    fy_trend_chart, fy_tax_chart, fy_breakdown_table,
    tax_efficiency_cards, harvest_table, stcg_risk_table, offset_table,
)
from components.trades import trade_frequency_chart, trade_volume_chart, trades_table, trades_section
from components.concentration import sector_pie_chart, stock_treemap, stock_bar_chart, concentration_section
from components.tlh import (
    tlh_action_cards, tlh_impact_chart, tlh_waterfall_chart,
    tlh_priority_table, carry_forward_table, tlh_section,
)
from components.dividends import dividend_section


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    title="Zerodha Portfolio Review",
    suppress_callback_exceptions=True,
)
server = app.server  # For WSGI deployment


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

app.layout = dbc.Container([

    # Header
    dbc.Row(
        dbc.Col(
            html.Div([
                html.H2("📊 Zerodha Portfolio Review", className="app-title"),
                html.P("Upload your Zerodha statements to get a full portfolio breakdown.",
                       className="text-muted"),
            ], className="app-header"),
        )
    ),

    html.Hr(className="divider"),

    # Hidden stores for parsed data
    dcc.Store(id="store-tradebook", storage_type="memory"),
    dcc.Store(id="store-pnl",       storage_type="memory"),
    dcc.Store(id="store-holdings",  storage_type="memory"),
    dcc.Store(id="store-dividends", storage_type="memory"),

    # Upload section (always visible)
    upload_section(),

    html.Hr(className="divider"),

    # Tabbed analytics sections
    dbc.Tabs(
        id="main-tabs",
        active_tab="tab-holdings",
        className="mt-2 mb-3",
        children=[
            dbc.Tab(label="📈 Holdings",      tab_id="tab-holdings"),
            dbc.Tab(label="💰 Realized P&L",  tab_id="tab-pnl"),
            dbc.Tab(label="🔄 Trade History", tab_id="tab-trades"),
            dbc.Tab(label="🎯 Concentration", tab_id="tab-concentration"),
            dbc.Tab(label="🌿 Tax Harvesting", tab_id="tab-tlh"),
            dbc.Tab(label="💸 Dividends",      tab_id="tab-dividends"),
        ],
    ),

    html.Div(id="tab-content", className="mt-2"),

    html.Hr(className="divider"),
    html.P(
        "All data is processed locally. Nothing is sent to any server.",
        className="text-center text-muted footer-note",
    ),

], fluid=True, className="main-container")


# ---------------------------------------------------------------------------
# Callbacks: file upload → parse → store
# ---------------------------------------------------------------------------

def _upload_callback(contents, filename, parser_fn, store_name):
    if contents is None:
        return no_update, no_update
    try:
        df = parser_fn(contents, filename)
        status = html.Span(f"✅ {filename} loaded ({len(df)} rows)", style={"color": "#00c853"})
        return df.to_json(date_format="iso", orient="split"), status
    except Exception as e:
        status = html.Span(f"❌ Error: {e}", style={"color": "#ff5252"})
        return no_update, status


@app.callback(
    Output("store-tradebook", "data"),
    Output("upload-tradebook-status", "children"),
    Input("upload-tradebook", "contents"),
    State("upload-tradebook", "filename"),
    prevent_initial_call=True,
)
def load_tradebook(contents, filename):
    return _upload_callback(contents, filename, parse_tradebook, "tradebook")


@app.callback(
    Output("store-pnl", "data"),
    Output("upload-pnl-status", "children"),
    Input("upload-pnl", "contents"),
    State("upload-pnl", "filename"),
    prevent_initial_call=True,
)
def load_pnl(contents, filename):
    return _upload_callback(contents, filename, parse_pnl, "pnl")


@app.callback(
    Output("store-holdings", "data"),
    Output("upload-holdings-status", "children"),
    Input("upload-holdings", "contents"),
    State("upload-holdings", "filename"),
    prevent_initial_call=True,
)
def load_holdings(contents, filename):
    return _upload_callback(contents, filename, parse_holdings, "holdings")


@app.callback(
    Output("store-dividends", "data"),
    Output("upload-dividends-status", "children"),
    Input("upload-dividends", "contents"),
    State("upload-dividends", "filename"),
    prevent_initial_call=True,
)
def load_dividends(contents, filename):
    return _upload_callback(contents, filename, parse_dividends, "dividends")


# ---------------------------------------------------------------------------
# Callback: tab content renderer
# ---------------------------------------------------------------------------

def _df_from_store(store_data):
    if not store_data:
        return None
    try:
        return pd.read_json(store_data, orient="split")
    except Exception:
        return None


@app.callback(
    Output("tab-content", "children"),
    Input("main-tabs", "active_tab"),
    Input("store-tradebook", "data"),
    Input("store-pnl", "data"),
    Input("store-holdings", "data"),
    Input("store-dividends", "data"),
)
def render_tab(active_tab, tb_data, pnl_data, holdings_data, div_data):
    tb_df = _df_from_store(tb_data)
    pnl_df = _df_from_store(pnl_data)
    h_df = _df_from_store(holdings_data)
    div_df = _df_from_store(div_data)

    # Fix date columns after JSON round-trip
    if tb_df is not None and "trade_date" in tb_df.columns:
        tb_df["trade_date"] = pd.to_datetime(tb_df["trade_date"])
    if pnl_df is not None:
        for col in ("buy_date", "sell_date"):
            if col in pnl_df.columns:
                pnl_df[col] = pd.to_datetime(pnl_df[col])
    if div_df is not None and "ex_date" in div_df.columns:
        div_df["ex_date"] = pd.to_datetime(div_df["ex_date"])

    if active_tab == "tab-holdings":
        return _render_holdings(h_df)
    elif active_tab == "tab-pnl":
        return _render_pnl(pnl_df, tb_df=tb_df, h_df=h_df)
    elif active_tab == "tab-trades":
        return _render_trades(tb_df)
    elif active_tab == "tab-concentration":
        return _render_concentration(h_df)
    elif active_tab == "tab-tlh":
        return _render_tlh(pnl_df, tb_df=tb_df, h_df=h_df)
    elif active_tab == "tab-dividends":
        return _render_dividends(div_df)
    return html.Div()


def _no_data_alert(msg: str) -> dbc.Alert:
    return dbc.Alert(
        [html.Strong("No data yet. "), msg],
        color="secondary",
        className="mt-3",
    )


# ---------------------------------------------------------------------------
# Per-tab render helpers
# ---------------------------------------------------------------------------

def _render_holdings(h_df):
    if h_df is None or h_df.empty:
        return _no_data_alert("Upload your Holdings CSV to see portfolio analysis.")

    return html.Div([
        html.H4("📈 Portfolio Holdings", className="section-title"),
        summary_cards(h_df),
        dcc.Graph(figure=holdings_bar_chart(h_df), className="mb-4"),
        holdings_table(h_df),
    ], className="section-block")


def _render_pnl(pnl_df, tb_df=None, h_df=None):
    if pnl_df is None or pnl_df.empty:
        return _no_data_alert("Upload your P&L Statement to see realized gains breakdown.")

    return html.Div([
        # ── Realized P&L overview ──────────────────────────────────────────
        html.H4("💰 Realized P&L", className="section-title"),
        pnl_summary_cards(pnl_df),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=pnl_bar_chart(pnl_df)), md=8),
            dbc.Col(dcc.Graph(figure=pnl_pie_chart(pnl_df)), md=4),
        ], className="g-3 mb-4"),
        pnl_table(pnl_df),

        html.Hr(className="divider"),

        # ── Year-wise STCG / LTCG trend ───────────────────────────────────
        html.H5("📅 Long-Term vs Short-Term Profit by Financial Year",
                className="section-title mt-3"),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=fy_trend_chart(pnl_df)), md=7),
            dbc.Col(dcc.Graph(figure=fy_tax_chart(pnl_df)), md=5),
        ], className="g-3 mb-3"),
        fy_breakdown_table(pnl_df),

        html.Hr(className="divider"),

        # ── Tax efficiency scorecard ───────────────────────────────────────
        html.H5("🧮 Tax Efficiency Scorecard", className="section-title mt-3"),
        tax_efficiency_cards(pnl_df, h_df, tb_df),

        html.Hr(className="divider"),

        # ── Harvest opportunities ──────────────────────────────────────────
        html.H5("⏳ LTCG Harvest Opportunities",
                className="section-title mt-3"),
        dbc.Alert(
            "Positions held ≥ 335 days that will become LTCG (taxed at 10%) "
            "within the next 30 days — consider holding instead of selling now.",
            color="info", className="mb-2 small",
        ),
        harvest_table(h_df, tb_df),

        html.Hr(className="divider"),

        # ── STCG at risk ───────────────────────────────────────────────────
        html.H5("⚠️ Unrealized STCG-at-Risk",
                className="section-title mt-3"),
        dbc.Alert(
            "Profitable open positions held < 1 year. "
            "Selling these today will attract STCG tax at 15%.",
            color="warning", className="mb-2 small",
        ),
        stcg_risk_table(h_df, tb_df),

        html.Hr(className="divider"),

        # ── Tax-loss harvest (STCG offset) ─────────────────────────────────
        html.H5("🔄 Loss-Harvesting Candidates",
                className="section-title mt-3"),
        dbc.Alert(
            "Open positions currently at a loss. "
            "Selling these realises a loss that offsets your realized STCG, "
            "reducing the 15% tax liability.",
            color="secondary", className="mb-2 small",
        ),
        offset_table(pnl_df, h_df),
    ], className="section-block")


def _render_trades(tb_df):
    if tb_df is None or tb_df.empty:
        return _no_data_alert("Upload your Tradebook CSV to see trade history.")

    freq = monthly_trade_frequency(tb_df)
    total_trades = len(tb_df)
    buy_count = len(tb_df[tb_df["trade_type"] == "BUY"])
    sell_count = len(tb_df[tb_df["trade_type"] == "SELL"])

    stat_cards = dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.P("Total Trades", className="card-label text-muted mb-1"),
            html.H5(f"{total_trades:,}", style={"color": "#4fc3f7", "fontWeight": 700}),
        ]), className="summary-card"), md=3, xs=6),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.P("Buy Trades", className="card-label text-muted mb-1"),
            html.H5(f"{buy_count:,}", style={"color": "#4fc3f7", "fontWeight": 700}),
        ]), className="summary-card"), md=3, xs=6),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.P("Sell Trades", className="card-label text-muted mb-1"),
            html.H5(f"{sell_count:,}", style={"color": "#ef9a9a", "fontWeight": 700}),
        ]), className="summary-card"), md=3, xs=6),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.P("Active Months", className="card-label text-muted mb-1"),
            html.H5(f"{len(freq):,}", style={"color": "#ce93d8", "fontWeight": 700}),
        ]), className="summary-card"), md=3, xs=6),
    ], className="g-3 mb-4")

    return html.Div([
        html.H4("🔄 Trade History", className="section-title"),
        stat_cards,
        dbc.Row([
            dbc.Col(dcc.Graph(figure=trade_frequency_chart(tb_df)), md=6),
            dbc.Col(dcc.Graph(figure=trade_volume_chart(tb_df)), md=6),
        ], className="g-3 mb-4"),
        trades_table(tb_df),
    ], className="section-block")


def _render_concentration(h_df):
    if h_df is None or h_df.empty:
        return _no_data_alert("Upload your Holdings CSV to see concentration analysis.")

    return html.Div([
        html.H4("🎯 Portfolio Concentration", className="section-title"),
        dbc.Row([
            dbc.Col(dcc.Graph(figure=sector_pie_chart(h_df)), md=5),
            dbc.Col(dcc.Graph(figure=stock_treemap(h_df)), md=7),
        ], className="g-3 mb-4"),
        dcc.Graph(figure=stock_bar_chart(h_df)),
    ], className="section-block")


def _render_tlh(pnl_df, tb_df=None, h_df=None):
    if pnl_df is None or pnl_df.empty:
        return _no_data_alert(
            "Upload your P&L Statement (and optionally Holdings + Tradebook) "
            "to run Tax Loss Harvesting analysis."
        )

    return html.Div([
        html.H4("🌿 Tax Loss Harvesting (TLH) Analysis", className="section-title"),
        dbc.Alert([
            html.Strong("What is TLH? "),
            "Sell loss-making positions to offset capital gains tax. "
            "STCL offsets STCG (15%) first, then LTCG (10%). "
            "LTCL offsets LTCG only. Unused losses carry forward for 8 assessment years.",
        ], color="info", className="mb-4 small"),

        # Action cards
        tlh_action_cards(pnl_df, h_df, tb_df),

        # Before/after + waterfall
        dbc.Row([
            dbc.Col(dcc.Graph(figure=tlh_impact_chart(pnl_df, h_df, tb_df)), md=6),
            dbc.Col(dcc.Graph(figure=tlh_waterfall_chart(pnl_df, h_df, tb_df)), md=6),
        ], className="g-3 mb-4"),

        html.H5("🏆 Priority Harvest Candidates", className="section-title mt-2"),
        dbc.Alert(
            "Sorted by total tax saving — highest first. "
            "Harvest Rank #1 before others for maximum benefit. "
            "STCL (orange) offsets STCG+LTCG; LTCL (purple) offsets LTCG only.",
            color="secondary", className="mb-2 small",
        ),
        tlh_priority_table(pnl_df, h_df, tb_df),

        html.Hr(className="divider"),

        html.H5("📋 Capital Loss Carry-Forward Tracker", className="section-title mt-2"),
        dbc.Alert([
            html.Strong("⚠️ Important: "),
            "Declare losses in your ITR every year, even if no tax is due, "
            "to preserve carry-forward eligibility for up to 8 assessment years.",
        ], color="warning", className="mb-2 small"),
        carry_forward_table(pnl_df),
    ], className="section-block")


def _render_dividends(div_df):
    if div_df is None or div_df.empty:
        return _no_data_alert("Upload your Zerodha Dividend Statement (XLSX) to see dividend tax analysis.")
    return dividend_section(div_df)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8051)
