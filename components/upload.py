"""components/upload.py – File upload cards for Tradebook, P&L, and Holdings."""

from dash import dcc, html
import dash_bootstrap_components as dbc


def _upload_card(upload_id: str, label: str, description: str, icon: str) -> dbc.Card:
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Span(icon, className="upload-icon"),
                html.H5(label, className="upload-label"),
                html.P(description, className="upload-desc text-muted"),
            ], className="text-center mb-3"),
            dcc.Upload(
                id=upload_id,
                children=html.Div([
                    html.Span("📂 ", style={"fontSize": "1.4rem"}),
                    html.Span("Drag & drop or "),
                    html.A("click to browse", style={"textDecoration": "underline", "cursor": "pointer"}),
                ]),
                className="upload-zone",
                multiple=False,
            ),
            html.Div(id=f"{upload_id}-status", className="upload-status mt-2 text-center"),
        ]),
        className="upload-card h-100",
    )


def upload_section() -> html.Div:
    return html.Div([
        html.H4("📁 Upload Zerodha Statements", className="section-title"),
        html.P(
            "Upload your Zerodha statement files (CSV or XLSX). "
            "All processing happens locally in your browser session.",
            className="text-muted mb-4",
        ),
        dbc.Row([
            dbc.Col(
                _upload_card(
                    "upload-tradebook",
                    "Tradebook",
                    "Trade-by-trade history (CSV)",
                    "📊",
                ),
                md=3,
            ),
            dbc.Col(
                _upload_card(
                    "upload-pnl",
                    "P&L Statement",
                    "Realized gains/losses (CSV or XLSX)",
                    "💰",
                ),
                md=3,
            ),
            dbc.Col(
                _upload_card(
                    "upload-holdings",
                    "Holdings",
                    "Current portfolio snapshot (CSV)",
                    "📈",
                ),
                md=3,
            ),
            dbc.Col(
                _upload_card(
                    "upload-dividends",
                    "Dividends",
                    "Equity dividend statement (XLSX)",
                    "💸",
                ),
                md=3,
            ),
        ], className="g-3"),
    ], className="section-block")
