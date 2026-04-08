"""
parser.py – Zerodha statement file parser.

Supports:
  - Tradebook CSV  (trade-by-trade history)
  - P&L Statement  CSV or XLSX
  - Holdings CSV   (current portfolio snapshot)

Each function returns a cleaned pandas DataFrame with standardised columns.
"""

import io
import base64
import pandas as pd


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _decode_upload(contents: str) -> io.BytesIO:
    """Decode a Dash dcc.Upload base64 content string to a BytesIO buffer."""
    _content_type, content_string = contents.split(",", 1)
    decoded = base64.b64decode(content_string)
    return io.BytesIO(decoded)


def _read_file(buf: io.BytesIO, filename: str) -> pd.DataFrame:
    """Read CSV or XLSX from a BytesIO buffer based on filename extension."""
    fname = filename.lower()
    if fname.endswith(".xlsx") or fname.endswith(".xls"):
        return pd.read_excel(buf, engine="openpyxl")
    else:
        # Try common Zerodha CSV encodings
        for enc in ("utf-8", "latin-1"):
            buf.seek(0)
            try:
                return pd.read_csv(buf, encoding=enc)
            except UnicodeDecodeError:
                continue
        buf.seek(0)
        return pd.read_csv(buf)


# ---------------------------------------------------------------------------
# Tradebook parser
# ---------------------------------------------------------------------------

TRADEBOOK_COLS = {
    # Zerodha column name variations → standardised name
    "trade_date": "trade_date",
    "order_execution_time": "trade_date",
    "tradingsymbol": "symbol",
    "symbol": "symbol",
    "trade_type": "trade_type",
    "buy/sell": "trade_type",
    "quantity": "quantity",
    "price": "price",
    "exchange": "exchange",
    "segment": "segment",
    "order_id": "order_id",
    "trade_id": "trade_id",
    "isin": "isin",
}


def parse_tradebook(contents: str, filename: str) -> pd.DataFrame:
    """Parse Zerodha Tradebook CSV/XLSX."""
    buf = _decode_upload(contents)
    df = _read_file(buf, filename)

    # Normalise column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # If both trade_date and order_execution_time exist, drop the latter to
    # avoid both mapping to "trade_date" and producing duplicate columns.
    if "trade_date" in df.columns and "order_execution_time" in df.columns:
        df = df.drop(columns=["order_execution_time"])

    df.rename(columns={k: v for k, v in TRADEBOOK_COLS.items() if k in df.columns}, inplace=True)

    # Ensure required columns exist
    required = {"trade_date", "symbol", "trade_type", "quantity", "price"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Tradebook missing columns: {missing}. Found: {list(df.columns)}")

    df["trade_date"] = pd.to_datetime(df["trade_date"], dayfirst=True, errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0.0)
    df["trade_type"] = df["trade_type"].str.upper().str.strip()
    df["symbol"] = df["symbol"].str.upper().str.strip()

    return df.dropna(subset=["trade_date"]).sort_values("trade_date").reset_index(drop=True)


# ---------------------------------------------------------------------------
# P&L Statement parser
# ---------------------------------------------------------------------------

PNL_COLS = {
    "tradingsymbol": "symbol",
    "symbol": "symbol",
    "isin": "isin",
    "buy_date": "buy_date",
    "sell_date": "sell_date",
    "buy_price": "buy_price",
    "sell_price": "sell_price",
    "quantity": "quantity",
    "buy_value": "buy_value",
    "sell_value": "sell_value",
    "realized_pnl": "realized_pnl",
    "realized_p&l": "realized_pnl",
    "pnl": "realized_pnl",
    "net_pnl": "realized_pnl",
    "unrealized_p&l": "unrealized_pnl",
    "unrealized_pnl": "unrealized_pnl",
    "realized_p&l_pct.": "realized_pnl_pct",
    "unrealized_p&l_pct.": "unrealized_pnl_pct",
}


def parse_pnl(contents: str, filename: str) -> pd.DataFrame:
    """Parse Zerodha P&L Statement CSV/XLSX."""
    buf = _decode_upload(contents)

    # Zerodha XLSX P&L often has header rows to skip; detect by reading raw
    raw = _read_file(buf, filename)
    raw.columns = [c.strip().lower().replace(" ", "_") for c in raw.columns]

    # If the file has multiple sheets or leading summary rows, skip until
    # we find a row that looks like real data
    if "tradingsymbol" not in raw.columns and "symbol" not in raw.columns:
        # Re-read skipping rows until we find a symbol-like header
        buf.seek(0)
        for skip in range(1, 50):
            try:
                buf.seek(0)
                if filename.lower().endswith((".xlsx", ".xls")):
                    trial = pd.read_excel(buf, skiprows=skip, engine="openpyxl")
                else:
                    trial = pd.read_csv(buf, skiprows=skip)
                trial.columns = [c.strip().lower().replace(" ", "_") for c in trial.columns]
                if "tradingsymbol" in trial.columns or "symbol" in trial.columns:
                    raw = trial
                    break
            except Exception:
                continue

    raw.rename(columns={k: v for k, v in PNL_COLS.items() if k in raw.columns}, inplace=True)

    for col in ("buy_date", "sell_date"):
        if col in raw.columns:
            raw[col] = pd.to_datetime(raw[col], dayfirst=True, errors="coerce")

    for col in ("buy_price", "sell_price", "buy_value", "sell_value", "realized_pnl",
                "unrealized_pnl", "realized_pnl_pct", "unrealized_pnl_pct"):
        if col in raw.columns:
            raw[col] = pd.to_numeric(raw[col], errors="coerce")

    if "quantity" in raw.columns:
        raw["quantity"] = pd.to_numeric(raw["quantity"], errors="coerce").fillna(0)

    if "symbol" in raw.columns:
        raw["symbol"] = raw["symbol"].str.upper().str.strip()

    # Compute holding period and STCG/LTCG classification
    if "buy_date" in raw.columns and "sell_date" in raw.columns:
        raw["holding_days"] = (raw["sell_date"] - raw["buy_date"]).dt.days
        raw["tax_type"] = raw["holding_days"].apply(
            lambda d: "LTCG" if pd.notna(d) and d >= 365 else "STCG"
        )

    if "symbol" not in raw.columns:
        raise ValueError(
            "P&L file is missing a 'Symbol' column. "
            "Please ensure this is a valid Zerodha P&L statement. "
            f"Found columns: {list(raw.columns)}"
        )

    return raw.dropna(subset=["symbol"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Holdings parser
# ---------------------------------------------------------------------------

HOLDINGS_COLS = {
    "tradingsymbol": "symbol",
    "symbol": "symbol",
    "isin": "isin",
    "quantity": "quantity",
    "quantity_available": "quantity",   # Zerodha XLSX uses "Quantity Available"
    "average_price": "avg_price",
    "average_cost": "avg_price",        # Zerodha XLSX uses "Average cost"
    "average cost": "avg_price",
    "last_price": "ltp",
    "ltp": "ltp",
    "close_price": "ltp",
    "pnl": "unrealized_pnl",
    "p&l": "unrealized_pnl",
    "day_change": "day_change",
    "day_change_percentage": "day_change_pct",
}


def parse_holdings(contents: str, filename: str) -> pd.DataFrame:
    """Parse Zerodha Holdings CSV/XLSX."""
    buf = _decode_upload(contents)
    df = _read_file(buf, filename)

    def _normalize_cols(frame: pd.DataFrame) -> pd.DataFrame:
        frame.columns = [c.strip().lower().replace(" ", "_").replace("&", "and") for c in frame.columns]
        return frame

    df = _normalize_cols(df)

    # Zerodha Holdings XLSX has ~22 summary rows before the real header; detect and skip them
    if "symbol" not in df.columns and "tradingsymbol" not in df.columns:
        buf.seek(0)
        for skip in range(1, 26):
            try:
                buf.seek(0)
                if filename.lower().endswith((".xlsx", ".xls")):
                    trial = pd.read_excel(buf, skiprows=skip, engine="openpyxl")
                else:
                    trial = pd.read_csv(buf, skiprows=skip)
                trial = _normalize_cols(trial)
                if "symbol" in trial.columns or "tradingsymbol" in trial.columns:
                    df = trial
                    break
            except Exception:
                continue

    # Fix: map p_and_l back
    df.rename(columns={"p_and_l": "unrealized_pnl"}, inplace=True)
    df.rename(columns={k: v for k, v in HOLDINGS_COLS.items() if k in df.columns}, inplace=True)

    required = {"symbol", "quantity", "avg_price"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Holdings missing columns: {missing}. Found: {list(df.columns)}")

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["avg_price"] = pd.to_numeric(df["avg_price"], errors="coerce").fillna(0.0)
    df["symbol"] = df["symbol"].str.upper().str.strip()

    if "ltp" in df.columns:
        df["ltp"] = pd.to_numeric(df["ltp"], errors="coerce").fillna(0.0)
    else:
        df["ltp"] = df["avg_price"]  # fallback

    df["invested_value"] = df["quantity"] * df["avg_price"]
    df["current_value"] = df["quantity"] * df["ltp"]
    df["unrealized_pnl"] = df["current_value"] - df["invested_value"]
    df["unrealized_pnl_pct"] = (
        (df["unrealized_pnl"] / df["invested_value"].replace(0, float("nan"))) * 100
    ).round(2)

    return df[df["quantity"] > 0].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Dividends parser
# ---------------------------------------------------------------------------

DIVIDEND_COLS = {
    "symbol": "symbol",
    "tradingsymbol": "symbol",
    "isin": "isin",
    "ex-date": "ex_date",
    "ex_date": "ex_date",
    "quantity": "quantity",
    "dividend_per_share": "dividend_per_share",
    "dividend per share": "dividend_per_share",
    "net_dividend_amount": "net_dividend_amount",
    "net dividend amount": "net_dividend_amount",
}


def parse_dividends(contents: str, filename: str) -> pd.DataFrame:
    """Parse Zerodha Console dividend statement CSV/XLSX.

    The Zerodha export has ~14 summary/header rows before the real data.
    This function detects the actual header by looking for a 'Symbol' column.
    """
    buf = _decode_upload(contents)

    raw = _read_file(buf, filename)
    raw.columns = [str(c).strip().lower().replace(" ", "_") for c in raw.columns]

    # Check if the real data header is already present
    if "symbol" not in raw.columns and "tradingsymbol" not in raw.columns:
        buf.seek(0)
        for skip in range(1, 50):
            try:
                buf.seek(0)
                if filename.lower().endswith((".xlsx", ".xls")):
                    trial = pd.read_excel(buf, skiprows=skip, engine="openpyxl")
                else:
                    trial = pd.read_csv(buf, skiprows=skip)
                trial.columns = [str(c).strip().lower().replace(" ", "_") for c in trial.columns]
                if "symbol" in trial.columns or "tradingsymbol" in trial.columns:
                    raw = trial
                    break
            except Exception:
                continue

    # Normalise column names (handles "ex-date" → "ex_date" after lowering)
    raw.rename(columns={k: v for k, v in DIVIDEND_COLS.items() if k in raw.columns}, inplace=True)

    required = {"symbol", "ex_date", "net_dividend_amount"}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(
            f"Dividend file missing columns: {missing}. Found: {list(raw.columns)}"
        )

    raw["ex_date"] = pd.to_datetime(raw["ex_date"], dayfirst=True, errors="coerce")
    raw["net_dividend_amount"] = pd.to_numeric(raw["net_dividend_amount"], errors="coerce").fillna(0.0)

    for col in ("dividend_per_share", "quantity"):
        if col in raw.columns:
            raw[col] = pd.to_numeric(raw[col], errors="coerce").fillna(0.0)

    raw["symbol"] = raw["symbol"].str.upper().str.strip().str.rstrip("#")

    # Drop unnamed index columns that some XLSX exports include
    raw = raw.loc[:, ~raw.columns.str.startswith("unnamed")]

    return raw.dropna(subset=["ex_date"]).sort_values("ex_date").reset_index(drop=True)
