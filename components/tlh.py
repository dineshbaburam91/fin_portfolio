"""components/tlh.py – Tax Loss Harvesting analysis tab."""

import pandas as pd
import plotly.graph_objects as go
from dash import html, dash_table, dcc
import dash_bootstrap_components as dbc

from analytics import (
    tlh_full_analysis, tlh_impact_summary, loss_carry_forward,
)


def _fmt(v: float) -> str:
    return f"₹{v:,.0f}"


def _color(v: float) -> str:
    return "#00c853" if v >= 0 else "#ff5252"


# ---------------------------------------------------------------------------
# Impact summary cards
# ---------------------------------------------------------------------------

def tlh_action_cards(pnl_df, holdings_df, tradebook_df) -> dbc.Row:
    s = tlh_impact_summary(pnl_df, holdings_df, tradebook_df)
    if not s:
        return html.Div("No data available.", className="text-muted")

    saving_color = "#00c853" if s["total_saving"] > 0 else "#6c7086"

    items = [
        ("Realized STCG (this FY)",   _fmt(s["realized_stcg"]),   "#ffa726"),
        ("Realized LTCG (this FY)",   _fmt(s["realized_ltcg"]),   "#ab47bc"),
        ("Tax Before TLH",            _fmt(s["before_total_tax"]), "#ff5252"),
        ("Tax After TLH",             _fmt(s["after_total_tax"]),  "#4db6ac"),
        ("💡 Potential Tax Saving",   _fmt(s["total_saving"]),     saving_color),
        ("Harvestable STCL",          _fmt(s["harvestable_stcl"]), "#ef9a9a"),
        ("Harvestable LTCL",          _fmt(s["harvestable_ltcl"]), "#ce93d8"),
        ("Carry-Forward STCL",        _fmt(s["carry_fwd_stcl"]),   "#6c7086"),
    ]

    cols = [
        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.P(label, className="card-label text-muted mb-1",
                       style={"fontSize": "0.74rem"}),
                html.H6(value, style={"color": color, "fontWeight": 700, "margin": 0}),
            ]), className="summary-card"),
            md=True, xs=6,
        )
        for label, value, color in items
    ]
    return dbc.Row(cols, className="g-2 mb-4", style={"flexWrap": "wrap"})


# ---------------------------------------------------------------------------
# Before / after tax comparison chart
# ---------------------------------------------------------------------------

def tlh_impact_chart(pnl_df, holdings_df, tradebook_df) -> go.Figure:
    s = tlh_impact_summary(pnl_df, holdings_df, tradebook_df)
    if not s:
        return go.Figure()

    categories = ["STCG Tax", "LTCG Tax", "Total Tax"]
    before = [s["before_stcg_tax"], s["before_ltcg_tax"], s["before_total_tax"]]
    after  = [s["after_stcg_tax"],  s["after_ltcg_tax"],  s["after_total_tax"]]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Before TLH",
        x=categories, y=before,
        marker_color="#ff5252",
        text=[f"₹{v:,.0f}" for v in before],
        textposition="outside",
    ))
    fig.add_trace(go.Bar(
        name="After TLH",
        x=categories, y=after,
        marker_color="#4db6ac",
        text=[f"₹{v:,.0f}" for v in after],
        textposition="outside",
    ))

    saving = s["total_saving"]
    fig.add_annotation(
        text=f"💡 Total Saving: ₹{saving:,.0f}",
        xref="paper", yref="paper", x=0.5, y=1.12,
        showarrow=False,
        font=dict(size=14, color="#00c853" if saving > 0 else "#6c7086"),
    )

    fig.update_layout(
        barmode="group",
        title="Estimated Tax: Before vs After Harvesting Losses",
        yaxis_title="Tax Amount (₹)",
        legend=dict(orientation="h", y=1.02),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=80, b=40),
    )
    return fig


# ---------------------------------------------------------------------------
# Priority harvest table
# ---------------------------------------------------------------------------

def tlh_priority_table(pnl_df, holdings_df, tradebook_df) -> html.Div:
    df = tlh_full_analysis(pnl_df, holdings_df, tradebook_df)
    if df is None or df.empty:
        return dbc.Alert("No open loss positions found — nothing to harvest.",
                         color="success", className="mt-2")

    display_cols = [c for c in [
        "priority_rank", "symbol", "quantity", "avg_price", "ltp",
        "days_held", "loss_type", "realizable_loss",
        "stcg_offset_benefit", "ltcg_offset_benefit", "total_tax_saving",
    ] if c in df.columns]

    disp = df[display_cols].copy()
    if "earliest_buy_date" in disp.columns:
        disp["earliest_buy_date"] = pd.to_datetime(
            disp["earliest_buy_date"]
        ).dt.strftime("%d-%b-%Y")

    for col in ("avg_price", "ltp", "realizable_loss",
                "stcg_offset_benefit", "ltcg_offset_benefit", "total_tax_saving"):
        if col in disp.columns:
            disp[col] = disp[col].round(2)

    col_labels = {
        "priority_rank": "#", "symbol": "Symbol", "quantity": "Qty",
        "avg_price": "Avg Cost", "ltp": "LTP", "days_held": "Days Held",
        "loss_type": "Type", "realizable_loss": "Loss (₹)",
        "stcg_offset_benefit": "STCG Tax Saved (₹)",
        "ltcg_offset_benefit": "LTCG Tax Saved (₹)",
        "total_tax_saving": "Total Saving (₹)",
    }
    columns = [{"name": col_labels.get(c, c), "id": c} for c in display_cols]

    return dash_table.DataTable(
        data=disp.to_dict("records"),
        columns=columns,
        sort_action="native",
        page_size=15,
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#1e1e2e", "color": "#cdd6f4", "fontWeight": "bold"},
        style_cell={"backgroundColor": "#181825", "color": "#cdd6f4",
                    "border": "1px solid #313244", "textAlign": "right",
                    "padding": "7px 10px", "fontSize": "0.82rem"},
        style_cell_conditional=[
            {"if": {"column_id": "symbol"}, "textAlign": "left"},
            {"if": {"column_id": "loss_type"}, "textAlign": "center"},
            {"if": {"column_id": "priority_rank"}, "textAlign": "center",
             "fontWeight": "bold", "color": "#4fc3f7"},
        ],
        style_data_conditional=[
            {"if": {"filter_query": '{loss_type} = "STCL"', "column_id": "loss_type"},
             "color": "#ffa726"},
            {"if": {"filter_query": '{loss_type} = "LTCL"', "column_id": "loss_type"},
             "color": "#ce93d8"},
            {"if": {"filter_query": "{total_tax_saving} > 0", "column_id": "total_tax_saving"},
             "color": "#00c853"},
        ],
    )


# ---------------------------------------------------------------------------
# Loss offset waterfall chart
# ---------------------------------------------------------------------------

def tlh_waterfall_chart(pnl_df, holdings_df, tradebook_df) -> go.Figure:
    from analytics import _current_fy_realized, _apply_offset_rules, tlh_full_analysis

    realized = _current_fy_realized(pnl_df)
    candidates = tlh_full_analysis(pnl_df, holdings_df, tradebook_df)

    extra_stcl = 0.0
    extra_ltcl = 0.0
    if candidates is not None and not candidates.empty:
        extra_stcl = candidates[candidates["loss_type"] == "STCL"]["realizable_loss"].sum()
        extra_ltcl = candidates[candidates["loss_type"] == "LTCL"]["realizable_loss"].sum()

    labels = ["Gross STCG", "Realized STCL", "STCG Net",
              "Gross LTCG", "Realized LTCL", "LTCG Net",
              "Open STCL Harvest", "Open LTCL Harvest",
              "Final STCG Tax", "Final LTCG Tax"]

    stcg = realized["stcg"]
    stcl = realized["stcl"]
    ltcg = realized["ltcg"]
    ltcl = realized["ltcl"]
    net_stcg = max(0, stcg - stcl)
    residual_stcl = max(0, stcl - stcg)
    net_ltcg_pre = max(0, ltcg - ltcl - residual_stcl)
    net_ltcg_post = max(0, net_ltcg_pre - extra_stcl - extra_ltcl)
    final_net_stcg = max(0, net_stcg - extra_stcl)
    stcg_tax = final_net_stcg * 0.15
    ltcg_tax = max(0, net_ltcg_post - 100_000) * 0.10

    measures = ["absolute", "relative", "total",
                "absolute", "relative", "total",
                "relative", "relative",
                "absolute", "absolute"]
    values = [stcg, -stcl, net_stcg,
              ltcg, -(ltcl + residual_stcl), net_ltcg_pre,
              -extra_stcl, -extra_ltcl,
              stcg_tax, ltcg_tax]

    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=measures,
        x=labels,
        y=values,
        text=[f"₹{abs(v):,.0f}" for v in values],
        textposition="outside",
        connector={"line": {"color": "#313244"}},
        increasing={"marker": {"color": "#00c853"}},
        decreasing={"marker": {"color": "#ff5252"}},
        totals={"marker": {"color": "#4fc3f7"}},
    ))

    fig.update_layout(
        title="TLH Waterfall: From Gross Gains to Final Tax",
        yaxis_title="Amount (₹)",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=60, b=80),
        xaxis=dict(tickangle=-30),
    )
    return fig


# ---------------------------------------------------------------------------
# Carry-forward loss tracker
# ---------------------------------------------------------------------------

def carry_forward_table(pnl_df) -> html.Div:
    df = loss_carry_forward(pnl_df)
    if df is None or df.empty:
        return dbc.Alert(
            "No carry-forward losses identified from P&L history.",
            color="secondary", className="mt-2"
        )

    col_labels = {
        "fy": "Financial Year", "net_stcl": "Net STCL (₹)", "net_ltcl": "Net LTCL (₹)",
        "expires_after_fy": "Expires After FY", "status": "Status",
    }
    columns = [{"name": col_labels.get(c, c), "id": c} for c in df.columns]

    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=columns,
        sort_action="native",
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#1e1e2e", "color": "#cdd6f4", "fontWeight": "bold"},
        style_cell={"backgroundColor": "#181825", "color": "#cdd6f4",
                    "border": "1px solid #313244", "textAlign": "right",
                    "padding": "8px 12px", "fontSize": "0.83rem"},
        style_cell_conditional=[
            {"if": {"column_id": "fy"}, "textAlign": "left"},
            {"if": {"column_id": "status"}, "textAlign": "center"},
            {"if": {"column_id": "expires_after_fy"}, "textAlign": "center"},
        ],
        style_data_conditional=[
            {"if": {"filter_query": '{status} = "Active"', "column_id": "status"},
             "color": "#00c853"},
        ],
    )


# ---------------------------------------------------------------------------
# Full TLH tab layout
# ---------------------------------------------------------------------------

def tlh_section() -> html.Div:
    return html.Div([
        html.H4("🌿 Tax Loss Harvesting (TLH) Analysis", className="section-title"),
        dbc.Alert([
            html.Strong("What is TLH? "),
            "Strategically sell loss-making positions to offset capital gains tax. "
            "In India: STCL offsets STCG (15%) first, then LTCG (10%). "
            "LTCL offsets LTCG only. Unused losses carry forward for 8 assessment years.",
        ], color="info", className="mb-4 small"),
        html.Div(id="tlh-cards"),
        dbc.Row([
            dbc.Col(dcc.Graph(id="tlh-impact-chart"), md=6),
            dbc.Col(dcc.Graph(id="tlh-waterfall-chart"), md=6),
        ], className="g-3 mb-4"),
        html.H5("🏆 Priority Harvest Candidates", className="section-title mt-2"),
        dbc.Alert(
            "Sorted by total tax saving (highest first). "
            "Rank #1 = harvest this first for maximum benefit.",
            color="secondary", className="mb-2 small",
        ),
        html.Div(id="tlh-priority-table"),
        html.Hr(className="divider"),
        html.H5("📋 Capital Loss Carry-Forward Tracker", className="section-title mt-2"),
        dbc.Alert(
            "Prior-year capital losses declared in ITR can be set off in future years (up to 8 AYs). "
            "Consult your CA to ensure these are captured in your returns.",
            color="secondary", className="mb-2 small",
        ),
        html.Div(id="tlh-carry-forward-table"),
    ], className="section-block")
