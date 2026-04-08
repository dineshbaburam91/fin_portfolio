"""components/concentration.py – Sector and stock concentration charts."""

import plotly.graph_objects as go
import plotly.express as px
from dash import html, dcc
import dash_bootstrap_components as dbc
import pandas as pd
from analytics import stock_concentration, sector_concentration


def sector_pie_chart(holdings_df: pd.DataFrame) -> go.Figure:
    df = sector_concentration(holdings_df)

    if df.empty:
        return go.Figure()

    fig = go.Figure(go.Pie(
        labels=df["sector"],
        values=df["current_value"],
        hole=0.42,
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b><br>₹%{value:,.0f}<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(
        title="Sector Allocation",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        legend=dict(orientation="v", x=1.02),
        margin=dict(t=50, r=120),
    )
    return fig


def stock_treemap(holdings_df: pd.DataFrame) -> go.Figure:
    df = stock_concentration(holdings_df)

    if df.empty:
        return go.Figure()

    fig = px.treemap(
        df,
        path=["symbol"],
        values="current_value",
        color="pct",
        color_continuous_scale=["#1a237e", "#4fc3f7", "#00c853"],
        custom_data=["pct"],
        title="Stock Concentration Treemap",
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>%{customdata[0]:.1f}%",
        hovertemplate="<b>%{label}</b><br>₹%{value:,.0f}<br>%{customdata[0]:.2f}%<extra></extra>",
    )
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        coloraxis_showscale=False,
        margin=dict(t=50),
    )
    return fig


def stock_bar_chart(holdings_df: pd.DataFrame) -> go.Figure:
    df = stock_concentration(holdings_df).head(20)

    if df.empty:
        return go.Figure()

    fig = go.Figure(go.Bar(
        x=df["symbol"],
        y=df["pct"],
        text=[f"{p:.1f}%" for p in df["pct"]],
        textposition="outside",
        marker=dict(
            color=df["pct"],
            colorscale=[[0, "#1a237e"], [0.5, "#4fc3f7"], [1, "#00c853"]],
            showscale=False,
        ),
    ))
    fig.update_layout(
        title="Top 20 Stock Allocation (%)",
        xaxis_title="Stock",
        yaxis_title="Portfolio %",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        margin=dict(t=50, b=80),
        xaxis=dict(tickangle=-40),
    )
    return fig


def concentration_section() -> html.Div:
    return html.Div([
        html.H4("🎯 Portfolio Concentration", className="section-title"),
        dbc.Row([
            dbc.Col(dcc.Graph(id="sector-pie-chart"), md=5),
            dbc.Col(dcc.Graph(id="stock-treemap"), md=7),
        ], className="g-3 mb-4"),
        dcc.Graph(id="stock-bar-chart"),
    ], className="section-block")
