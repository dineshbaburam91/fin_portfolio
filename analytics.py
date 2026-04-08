"""
analytics.py – Portfolio analytics derived from parsed Zerodha data.

Functions:
  - stcg_ltcg_summary(pnl_df)        → STCG/LTCG totals and per-stock breakdown
  - monthly_trade_frequency(tb_df)   → buy/sell counts by month
  - stock_concentration(holdings_df) → % allocation per stock
  - sector_concentration(holdings_df)→ % allocation per sector (static NSE mapping)
"""

import pandas as pd
import numpy as np


# ---------------------------------------------------------------------------
# Static sector mapping (NSE large/mid caps — extend as needed)
# ---------------------------------------------------------------------------

SECTOR_MAP = {
    # IT
    "TCS": "IT", "INFY": "IT", "WIPRO": "IT", "HCLTECH": "IT",
    "TECHM": "IT", "LTIM": "IT", "MPHASIS": "IT", "COFORGE": "IT",
    "PERSISTENT": "IT", "KPITTECH": "IT",
    # Banking & Finance
    "HDFCBANK": "Banking", "ICICIBANK": "Banking", "AXISBANK": "Banking",
    "KOTAKBANK": "Banking", "SBIN": "Banking", "BANKBARODA": "Banking",
    "INDUSINDBK": "Banking", "FEDERALBNK": "Banking", "IDFCFIRSTB": "Banking",
    "BAJFINANCE": "NBFC", "BAJAJFINSV": "NBFC", "CHOLAFIN": "NBFC",
    "MUTHOOTFIN": "NBFC", "MANAPPURAM": "NBFC",
    # Auto
    "MARUTI": "Auto", "TATAMOTORS": "Auto", "M&M": "Auto",
    "BAJAJ-AUTO": "Auto", "HEROMOTOCO": "Auto", "EICHERMOT": "Auto",
    "TVSMOTOR": "Auto", "ASHOKLEY": "Auto",
    # Pharma
    "SUNPHARMA": "Pharma", "DRREDDY": "Pharma", "CIPLA": "Pharma",
    "DIVISLAB": "Pharma", "AUROPHARMA": "Pharma", "LUPIN": "Pharma",
    "BIOCON": "Pharma", "ALKEM": "Pharma",
    # Energy / Oil & Gas
    "RELIANCE": "Energy", "ONGC": "Energy", "IOC": "Energy",
    "BPCL": "Energy", "GAIL": "Energy", "POWERGRID": "Energy",
    "NTPC": "Energy", "ADANIGREEN": "Energy", "ADANIPORTS": "Energy",
    "TATAPOWER": "Energy",
    # FMCG
    "HINDUNILVR": "FMCG", "ITC": "FMCG", "NESTLEIND": "FMCG",
    "BRITANNIA": "FMCG", "DABUR": "FMCG", "MARICO": "FMCG",
    "COLPAL": "FMCG", "GODREJCP": "FMCG",
    # Metals & Mining
    "TATASTEEL": "Metals", "JSWSTEEL": "Metals", "HINDALCO": "Metals",
    "VEDL": "Metals", "COALINDIA": "Metals", "NMDC": "Metals",
    # Telecom
    "BHARTIARTL": "Telecom", "IDEA": "Telecom",
    # Cement
    "ULTRACEMCO": "Cement", "SHREECEM": "Cement", "AMBUJACEM": "Cement",
    "ACC": "Cement", "RAMCOCEM": "Cement",
    # Real Estate
    "DLF": "Real Estate", "GODREJPROP": "Real Estate", "OBEROIRLTY": "Real Estate",
    # Insurance
    "HDFCLIFE": "Insurance", "SBILIFE": "Insurance", "ICICIGI": "Insurance",
    "ICICIPRULI": "Insurance",
    # Consumer Durables
    "TITAN": "Consumer Durables", "HAVELLS": "Consumer Durables",
    "VOLTAS": "Consumer Durables", "WHIRLPOOL": "Consumer Durables",
}


def _get_sector(symbol: str) -> str:
    """Return sector for a symbol; defaults to 'Others'."""
    # Strip common suffixes like -EQ, -BE etc.
    base = symbol.split("-")[0].split(":")[0].upper()
    return SECTOR_MAP.get(base, "Others")


# ---------------------------------------------------------------------------
# STCG / LTCG summary
# ---------------------------------------------------------------------------

def stcg_ltcg_summary(pnl_df: pd.DataFrame) -> dict:
    """
    Returns a dict with:
      - 'total_realized': float
      - 'stcg': float
      - 'ltcg': float
      - 'by_stock': DataFrame with columns [symbol, stcg, ltcg, total]
      - 'tax_type_series': DataFrame with columns [tax_type, realized_pnl]
    """
    if pnl_df is None or pnl_df.empty or "realized_pnl" not in pnl_df.columns:
        return {
            "total_realized": 0.0, "stcg": 0.0, "ltcg": 0.0,
            "by_stock": pd.DataFrame(), "tax_type_series": pd.DataFrame()
        }

    df = pnl_df.copy()
    if "tax_type" not in df.columns:
        df["tax_type"] = "STCG"

    stcg = df[df["tax_type"] == "STCG"]["realized_pnl"].sum()
    ltcg = df[df["tax_type"] == "LTCG"]["realized_pnl"].sum()

    by_stock = (
        df.groupby(["symbol", "tax_type"])["realized_pnl"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("STCG", "LTCG"):
        if col not in by_stock.columns:
            by_stock[col] = 0.0
    by_stock["total"] = by_stock["STCG"] + by_stock["LTCG"]
    by_stock.columns.name = None

    tax_type_series = df.groupby("tax_type")["realized_pnl"].sum().reset_index()

    return {
        "total_realized": float(stcg + ltcg),
        "stcg": float(stcg),
        "ltcg": float(ltcg),
        "by_stock": by_stock,
        "tax_type_series": tax_type_series,
    }


# ---------------------------------------------------------------------------
# Trade frequency
# ---------------------------------------------------------------------------

def monthly_trade_frequency(tradebook_df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a DataFrame with columns: [month, BUY, SELL]
    indexed by calendar month (period string like '2023-06').
    """
    if tradebook_df is None or tradebook_df.empty:
        return pd.DataFrame(columns=["month", "BUY", "SELL"])

    df = tradebook_df.copy()
    df["month"] = df["trade_date"].dt.to_period("M").astype(str)
    freq = (
        df.groupby(["month", "trade_type"])["quantity"]
        .count()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("BUY", "SELL"):
        if col not in freq.columns:
            freq[col] = 0
    freq.columns.name = None
    return freq.sort_values("month").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Concentration
# ---------------------------------------------------------------------------

def stock_concentration(holdings_df: pd.DataFrame) -> pd.DataFrame:
    """Returns DataFrame [symbol, current_value, pct] sorted by pct desc."""
    if holdings_df is None or holdings_df.empty:
        return pd.DataFrame(columns=["symbol", "current_value", "pct"])

    df = holdings_df[["symbol", "current_value"]].copy()
    total = df["current_value"].sum()
    df["pct"] = ((df["current_value"] / total) * 100).round(2) if total > 0 else 0.0
    return df.sort_values("pct", ascending=False).reset_index(drop=True)


def sector_concentration(holdings_df: pd.DataFrame) -> pd.DataFrame:
    """Returns DataFrame [sector, current_value, pct] sorted by pct desc."""
    if holdings_df is None or holdings_df.empty:
        return pd.DataFrame(columns=["sector", "current_value", "pct"])

    df = holdings_df[["symbol", "current_value"]].copy()
    df["sector"] = df["symbol"].apply(_get_sector)
    grouped = df.groupby("sector")["current_value"].sum().reset_index()
    total = grouped["current_value"].sum()
    grouped["pct"] = ((grouped["current_value"] / total) * 100).round(2) if total > 0 else 0.0
    return grouped.sort_values("pct", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Portfolio summary stats
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Financial-year helpers
# ---------------------------------------------------------------------------

def _fy_label(date: pd.Timestamp) -> str:
    """Return Indian FY label e.g. 'FY 2023-24' for a given date."""
    year = date.year if date.month >= 4 else date.year - 1
    return f"FY {year}-{str(year + 1)[-2:]}"


# ---------------------------------------------------------------------------
# FY-wise P&L breakdown
# ---------------------------------------------------------------------------

def fy_pnl_breakdown(pnl_df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a DataFrame with columns:
      [fy, STCG, LTCG, total_realized, stcg_tax, ltcg_tax, net_after_tax]

    Uses sell_date to assign each trade to an Indian Financial Year (Apr–Mar).
    """
    if pnl_df is None or pnl_df.empty or "realized_pnl" not in pnl_df.columns:
        return pd.DataFrame(columns=["fy", "STCG", "LTCG", "total_realized",
                                      "stcg_tax", "ltcg_tax", "net_after_tax"])

    df = pnl_df.copy()
    date_col = "sell_date" if "sell_date" in df.columns else (
        "trade_date" if "trade_date" in df.columns else None
    )
    if date_col is None:
        return pd.DataFrame()

    df["fy"] = df[date_col].apply(_fy_label)
    if "tax_type" not in df.columns:
        df["tax_type"] = "STCG"

    grouped = (
        df.groupby(["fy", "tax_type"])["realized_pnl"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("STCG", "LTCG"):
        if col not in grouped.columns:
            grouped[col] = 0.0

    grouped["total_realized"] = grouped["STCG"] + grouped["LTCG"]
    grouped["stcg_tax"] = grouped["STCG"].clip(lower=0) * 0.15
    ltcg_exempt = 100_000  # ₹1 lakh LTCG exemption per FY
    grouped["ltcg_tax"] = (grouped["LTCG"].clip(lower=0) - ltcg_exempt).clip(lower=0) * 0.10
    grouped["net_after_tax"] = grouped["total_realized"] - grouped["stcg_tax"] - grouped["ltcg_tax"]

    grouped.columns.name = None
    return grouped.sort_values("fy").reset_index(drop=True)


# ---------------------------------------------------------------------------
# LTCG harvest candidates (open positions approaching 1-year mark)
# ---------------------------------------------------------------------------

def ltcg_harvest_candidates(
    holdings_df: pd.DataFrame,
    tradebook_df: pd.DataFrame,
    days_window: int = 30,
    reference_date: pd.Timestamp = None,
) -> pd.DataFrame:
    """
    Returns open positions where the earliest unsold lot was bought between
    (365 - days_window) and 364 days ago — i.e., they will become LTCG within
    the next `days_window` days if held.

    Columns: [symbol, qty, avg_buy_price, ltp, buy_date, days_held,
               days_to_ltcg, unrealized_pnl, unrealized_pnl_pct,
               est_stcg_tax_if_sold_now, est_ltcg_tax_after_wait, tax_saving]
    """
    if tradebook_df is None or tradebook_df.empty or holdings_df is None or holdings_df.empty:
        return pd.DataFrame()

    ref = reference_date or pd.Timestamp.today().normalize()

    # Earliest buy date per symbol still in holdings
    buys = tradebook_df[tradebook_df["trade_type"] == "BUY"].copy()
    earliest_buy = (
        buys.groupby("symbol")["trade_date"].min().reset_index()
        .rename(columns={"trade_date": "earliest_buy_date"})
    )

    df = holdings_df.merge(earliest_buy, on="symbol", how="left")
    df = df.dropna(subset=["earliest_buy_date"])
    df["days_held"] = (ref - df["earliest_buy_date"]).dt.days
    df["days_to_ltcg"] = 365 - df["days_held"]

    # Filter: within window of becoming LTCG
    mask = (df["days_to_ltcg"] > 0) & (df["days_to_ltcg"] <= days_window)
    candidates = df[mask].copy()

    if candidates.empty:
        return pd.DataFrame()

    # Tax estimates
    candidates["unrealized_pnl"] = candidates["current_value"] - candidates["invested_value"]
    candidates["unrealized_pnl_pct"] = (
        candidates["unrealized_pnl"] / candidates["invested_value"].replace(0, float("nan")) * 100
    ).round(2)

    gain = candidates["unrealized_pnl"].clip(lower=0)
    candidates["est_stcg_tax_if_sold_now"] = (gain * 0.15).round(2)
    candidates["est_ltcg_tax_after_wait"] = ((gain - 100_000).clip(lower=0) * 0.10).round(2)
    candidates["tax_saving"] = (
        candidates["est_stcg_tax_if_sold_now"] - candidates["est_ltcg_tax_after_wait"]
    ).round(2)

    out_cols = ["symbol", "quantity", "avg_price", "ltp",
                "earliest_buy_date", "days_held", "days_to_ltcg",
                "unrealized_pnl", "unrealized_pnl_pct",
                "est_stcg_tax_if_sold_now", "est_ltcg_tax_after_wait", "tax_saving"]
    return candidates[[c for c in out_cols if c in candidates.columns]].sort_values("days_to_ltcg")


# ---------------------------------------------------------------------------
# Unrealized STCG-at-risk (profitable open positions held < 1 year)
# ---------------------------------------------------------------------------

def unrealized_stcg_at_risk(
    holdings_df: pd.DataFrame,
    tradebook_df: pd.DataFrame,
    reference_date: pd.Timestamp = None,
) -> pd.DataFrame:
    """
    Returns profitable open positions that would generate STCG (taxed at 15%)
    if sold today because they have been held for less than 365 days.

    Columns: [symbol, quantity, avg_price, ltp, days_held, tax_type,
               unrealized_pnl, est_stcg_tax]
    """
    if tradebook_df is None or tradebook_df.empty or holdings_df is None or holdings_df.empty:
        return pd.DataFrame()

    ref = reference_date or pd.Timestamp.today().normalize()

    buys = tradebook_df[tradebook_df["trade_type"] == "BUY"].copy()
    earliest_buy = (
        buys.groupby("symbol")["trade_date"].min().reset_index()
        .rename(columns={"trade_date": "earliest_buy_date"})
    )

    df = holdings_df.merge(earliest_buy, on="symbol", how="left")
    df = df.dropna(subset=["earliest_buy_date"])
    df["days_held"] = (ref - df["earliest_buy_date"]).dt.days
    df["tax_type"] = df["days_held"].apply(lambda d: "LTCG" if d >= 365 else "STCG")

    stcg_at_risk = df[(df["tax_type"] == "STCG") & (df["unrealized_pnl"] > 0)].copy()
    if stcg_at_risk.empty:
        return pd.DataFrame()

    stcg_at_risk["est_stcg_tax"] = (stcg_at_risk["unrealized_pnl"] * 0.15).round(2)

    out_cols = ["symbol", "quantity", "avg_price", "ltp",
                "days_held", "tax_type", "unrealized_pnl",
                "unrealized_pnl_pct", "est_stcg_tax"]
    return stcg_at_risk[[c for c in out_cols if c in stcg_at_risk.columns]].sort_values(
        "unrealized_pnl", ascending=False
    ).reset_index(drop=True)


# ---------------------------------------------------------------------------
# STCG offset candidates (loss positions to harvest against realized STCG)
# ---------------------------------------------------------------------------

def stcg_offset_candidates(
    pnl_df: pd.DataFrame,
    holdings_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    If there is realized STCG this FY, find open positions currently at a loss
    that could be sold to offset it (tax-loss harvesting).

    Returns: [symbol, quantity, avg_price, ltp, unrealized_pnl,
               unrealized_pnl_pct, potential_stcg_offset, stcg_tax_saved]
    """
    if holdings_df is None or holdings_df.empty:
        return pd.DataFrame()

    # Current FY realized STCG
    current_fy = _fy_label(pd.Timestamp.today())
    if pnl_df is not None and not pnl_df.empty and "realized_pnl" in pnl_df.columns:
        date_col = "sell_date" if "sell_date" in pnl_df.columns else None
        if date_col:
            fy_df = pnl_df.copy()
            fy_df["fy"] = fy_df[date_col].apply(_fy_label)
            stcg_filter = fy_df[(fy_df["fy"] == current_fy) &
                                 (fy_df.get("tax_type", "STCG") == "STCG")]
            realized_stcg = stcg_filter["realized_pnl"].sum()
        else:
            realized_stcg = 0.0
    else:
        realized_stcg = 0.0

    loss_positions = holdings_df[holdings_df["unrealized_pnl"] < 0].copy()
    if loss_positions.empty:
        return pd.DataFrame()

    loss_positions["potential_stcg_offset"] = loss_positions["unrealized_pnl"].abs().clip(
        upper=max(0, realized_stcg)
    )
    loss_positions["stcg_tax_saved"] = (loss_positions["potential_stcg_offset"] * 0.15).round(2)

    out_cols = ["symbol", "quantity", "avg_price", "ltp",
                "unrealized_pnl", "unrealized_pnl_pct",
                "potential_stcg_offset", "stcg_tax_saved"]
    return loss_positions[[c for c in out_cols if c in loss_positions.columns]].sort_values(
        "unrealized_pnl"
    ).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Tax efficiency scorecard
# ---------------------------------------------------------------------------

def tax_efficiency_score(pnl_df: pd.DataFrame, holdings_df: pd.DataFrame,
                          tradebook_df: pd.DataFrame) -> dict:
    """
    Returns a dict of tax-efficiency metrics for the current FY:
      - realized_stcg, realized_ltcg
      - stcg_tax, ltcg_tax, total_tax
      - effective_tax_rate (tax / total_realized_gains)
      - ltcg_ratio (ltcg / total_positive_pnl)
      - harvest_candidates_count
      - stcg_at_risk_count
      - offset_candidates_count
      - score (0–100)
    """
    result = stcg_ltcg_summary(pnl_df)
    stcg = max(0, result["stcg"])
    ltcg = max(0, result["ltcg"])
    total_gain = stcg + ltcg

    stcg_tax = stcg * 0.15
    ltcg_tax = max(0, ltcg - 100_000) * 0.10
    total_tax = stcg_tax + ltcg_tax
    eff_rate = (total_tax / total_gain * 100) if total_gain > 0 else 0.0
    ltcg_ratio = (ltcg / total_gain * 100) if total_gain > 0 else 0.0

    harvest = ltcg_harvest_candidates(holdings_df, tradebook_df)
    stcg_risk = unrealized_stcg_at_risk(holdings_df, tradebook_df)
    offset = stcg_offset_candidates(pnl_df, holdings_df)

    # Score: higher LTCG ratio → better; lower effective rate → better
    score = min(100, max(0, int(ltcg_ratio * 0.6 + (15 - eff_rate) * 2.5)))

    return {
        "realized_stcg": round(result["stcg"], 2),
        "realized_ltcg": round(result["ltcg"], 2),
        "stcg_tax": round(stcg_tax, 2),
        "ltcg_tax": round(ltcg_tax, 2),
        "total_tax": round(total_tax, 2),
        "effective_tax_rate": round(eff_rate, 2),
        "ltcg_ratio": round(ltcg_ratio, 2),
        "harvest_candidates_count": len(harvest),
        "stcg_at_risk_count": len(stcg_risk),
        "offset_candidates_count": len(offset),
        "score": score,
    }


# ---------------------------------------------------------------------------
# Tax Loss Harvesting (TLH) — full analysis
# ---------------------------------------------------------------------------

LTCL_EXEMPT = 100_000   # ₹1L LTCG exemption per FY
STCG_RATE   = 0.15
LTCG_RATE   = 0.10


def _current_fy_realized(pnl_df: pd.DataFrame) -> dict:
    """Return {stcg, ltcg, stcl, ltcl} for the current FY from closed trades."""
    empty = {"stcg": 0.0, "ltcg": 0.0, "stcl": 0.0, "ltcl": 0.0}
    if pnl_df is None or pnl_df.empty or "realized_pnl" not in pnl_df.columns:
        return empty

    cur_fy = _fy_label(pd.Timestamp.today())
    date_col = "sell_date" if "sell_date" in pnl_df.columns else None
    if date_col is None:
        return empty

    df = pnl_df.copy()
    df["fy"] = df[date_col].apply(_fy_label)
    fy = df[df["fy"] == cur_fy].copy()
    if fy.empty:
        return empty

    if "tax_type" not in fy.columns:
        fy["tax_type"] = "STCG"

    stcg = fy[(fy["tax_type"] == "STCG") & (fy["realized_pnl"] > 0)]["realized_pnl"].sum()
    ltcg = fy[(fy["tax_type"] == "LTCG") & (fy["realized_pnl"] > 0)]["realized_pnl"].sum()
    stcl = abs(fy[(fy["tax_type"] == "STCG") & (fy["realized_pnl"] < 0)]["realized_pnl"].sum())
    ltcl = abs(fy[(fy["tax_type"] == "LTCG") & (fy["realized_pnl"] < 0)]["realized_pnl"].sum())
    return {"stcg": round(stcg, 2), "ltcg": round(ltcg, 2),
            "stcl": round(stcl, 2), "ltcl": round(ltcl, 2)}


def _apply_offset_rules(stcg: float, ltcg: float, stcl: float, ltcl: float) -> dict:
    """
    Indian capital loss set-off rules:
      1. STCL offsets STCG first, then remaining LTCG
      2. LTCL offsets LTCG only
      3. Remaining losses carry forward up to 8 AYs

    Returns dict with net gains and taxes after set-off.
    """
    # Step 1: STCL vs STCG
    net_stcg = max(0, stcg - stcl)
    residual_stcl = max(0, stcl - stcg)

    # Step 2: Residual STCL vs LTCG
    net_ltcg = max(0, ltcg - residual_stcl)
    residual_stcl_after_ltcg = max(0, residual_stcl - ltcg)

    # Step 3: LTCL vs net LTCG
    net_ltcg_after_ltcl = max(0, net_ltcg - ltcl)
    residual_ltcl = max(0, ltcl - net_ltcg)

    stcg_tax  = net_stcg * STCG_RATE
    ltcg_tax  = max(0, net_ltcg_after_ltcl - LTCL_EXEMPT) * LTCG_RATE
    total_tax = stcg_tax + ltcg_tax

    carry_fwd_stcl = residual_stcl_after_ltcg
    carry_fwd_ltcl = residual_ltcl

    return {
        "net_stcg": round(net_stcg, 2),
        "net_ltcg": round(net_ltcg_after_ltcl, 2),
        "stcg_tax": round(stcg_tax, 2),
        "ltcg_tax": round(ltcg_tax, 2),
        "total_tax": round(total_tax, 2),
        "carry_fwd_stcl": round(carry_fwd_stcl, 2),
        "carry_fwd_ltcl": round(carry_fwd_ltcl, 2),
    }


def tlh_full_analysis(
    pnl_df: pd.DataFrame,
    holdings_df: pd.DataFrame,
    tradebook_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Priority-ranked tax loss harvesting candidates.

    For each open loss position, computes:
      - loss_type (STCL / LTCL based on holding period)
      - realizable_loss (absolute value of unrealized_pnl)
      - stcg_offset_benefit  — how much STCG tax this loss offsets (STCL→STCG)
      - ltcg_offset_benefit  — how much LTCG tax this loss offsets (residual STCL→LTCG or LTCL→LTCG)
      - total_tax_saving
      - priority_rank (1 = harvest first)

    Returns DataFrame sorted by total_tax_saving descending.
    """
    if holdings_df is None or holdings_df.empty:
        return pd.DataFrame()

    ref = pd.Timestamp.today().normalize()

    # Attach earliest buy date
    if tradebook_df is not None and not tradebook_df.empty:
        buys = tradebook_df[tradebook_df["trade_type"] == "BUY"]
        earliest_buy = (
            buys.groupby("symbol")["trade_date"].min().reset_index()
            .rename(columns={"trade_date": "earliest_buy_date"})
        )
        df = holdings_df.merge(earliest_buy, on="symbol", how="left")
    else:
        df = holdings_df.copy()
        df["earliest_buy_date"] = pd.NaT

    df["days_held"] = (ref - df["earliest_buy_date"]).dt.days.fillna(0).astype(int)
    df["loss_type"] = df["days_held"].apply(lambda d: "LTCL" if d >= 365 else "STCL")

    # Only loss positions
    losses = df[df["unrealized_pnl"] < 0].copy()
    if losses.empty:
        return pd.DataFrame()

    losses["realizable_loss"] = losses["unrealized_pnl"].abs()

    # Current FY realized gains
    realized = _current_fy_realized(pnl_df)
    remaining_stcg = realized["stcg"] - realized["stcl"]   # already offset by realized STCL
    remaining_ltcg = realized["ltcg"] - realized["ltcl"]   # already offset by realized LTCL

    rows = []
    for _, row in losses.sort_values("realizable_loss", ascending=False).iterrows():
        loss = row["realizable_loss"]
        ltype = row["loss_type"]

        stcg_offset = 0.0
        ltcg_offset = 0.0

        if ltype == "STCL":
            # Offset STCG first
            stcg_absorb = min(loss, max(0, remaining_stcg))
            stcg_offset = stcg_absorb * STCG_RATE
            residual = loss - stcg_absorb
            # Residual STCL offsets LTCG
            ltcg_absorb = min(residual, max(0, remaining_ltcg))
            ltcg_offset = ltcg_absorb * LTCG_RATE
        else:  # LTCL
            # LTCL offsets LTCG only
            ltcg_absorb = min(loss, max(0, remaining_ltcg))
            ltcg_offset = ltcg_absorb * LTCG_RATE

        total_saving = round(stcg_offset + ltcg_offset, 2)

        rows.append({
            "symbol":            row["symbol"],
            "quantity":          row.get("quantity", 0),
            "avg_price":         round(row.get("avg_price", 0), 2),
            "ltp":               round(row.get("ltp", 0), 2),
            "days_held":         int(row["days_held"]),
            "loss_type":         ltype,
            "realizable_loss":   round(loss, 2),
            "stcg_offset_benefit": round(stcg_offset, 2),
            "ltcg_offset_benefit": round(ltcg_offset, 2),
            "total_tax_saving":  total_saving,
            "earliest_buy_date": row.get("earliest_buy_date", pd.NaT),
        })

    result = pd.DataFrame(rows)
    if result.empty:
        return result

    result = result.sort_values("total_tax_saving", ascending=False).reset_index(drop=True)
    result["priority_rank"] = result.index + 1
    return result


def tlh_impact_summary(
    pnl_df: pd.DataFrame,
    holdings_df: pd.DataFrame,
    tradebook_df: pd.DataFrame,
) -> dict:
    """
    Returns before/after comparison of tax liability if all harvestable losses are taken.

    Keys: before_{stcg,ltcg,total}_tax, after_{stcg,ltcg,total}_tax,
          total_saving, harvestable_stcl, harvestable_ltcl,
          carry_fwd_stcl, carry_fwd_ltcl
    """
    realized = _current_fy_realized(pnl_df)

    # Before TLH (already accounts for closed losses)
    before = _apply_offset_rules(
        realized["stcg"], realized["ltcg"],
        realized["stcl"], realized["ltcl"]
    )

    # Additional open losses available
    candidates = tlh_full_analysis(pnl_df, holdings_df, tradebook_df)
    extra_stcl = 0.0
    extra_ltcl = 0.0
    if not candidates.empty:
        extra_stcl = candidates[candidates["loss_type"] == "STCL"]["realizable_loss"].sum()
        extra_ltcl = candidates[candidates["loss_type"] == "LTCL"]["realizable_loss"].sum()

    after = _apply_offset_rules(
        realized["stcg"], realized["ltcg"],
        realized["stcl"] + extra_stcl,
        realized["ltcl"] + extra_ltcl,
    )

    return {
        "before_stcg_tax":   before["stcg_tax"],
        "before_ltcg_tax":   before["ltcg_tax"],
        "before_total_tax":  before["total_tax"],
        "after_stcg_tax":    after["stcg_tax"],
        "after_ltcg_tax":    after["ltcg_tax"],
        "after_total_tax":   after["total_tax"],
        "total_saving":      round(before["total_tax"] - after["total_tax"], 2),
        "harvestable_stcl":  round(extra_stcl, 2),
        "harvestable_ltcl":  round(extra_ltcl, 2),
        "carry_fwd_stcl":    after["carry_fwd_stcl"],
        "carry_fwd_ltcl":    after["carry_fwd_ltcl"],
        "realized_stcg":     realized["stcg"],
        "realized_ltcg":     realized["ltcg"],
    }


def loss_carry_forward(pnl_df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns FY-wise capital loss carry-forward tracker.

    Indian rules: capital losses can be carried forward for 8 assessment years
    (i.e., 8 subsequent FYs). They must be declared in ITR to be eligible.

    Columns: [fy, net_stcl, net_ltcl, carry_fwd_stcl, carry_fwd_ltcl,
               expires_after_fy, status]
    """
    if pnl_df is None or pnl_df.empty or "realized_pnl" not in pnl_df.columns:
        return pd.DataFrame()

    date_col = "sell_date" if "sell_date" in pnl_df.columns else None
    if date_col is None:
        return pd.DataFrame()

    df = pnl_df.copy()
    df["fy"] = df[date_col].apply(_fy_label)
    if "tax_type" not in df.columns:
        df["tax_type"] = "STCG"

    rows = []
    current_fy = _fy_label(pd.Timestamp.today())

    for fy, group in df.groupby("fy"):
        stcl = abs(group[(group["tax_type"] == "STCG") & (group["realized_pnl"] < 0)]["realized_pnl"].sum())
        ltcl = abs(group[(group["tax_type"] == "LTCG") & (group["realized_pnl"] < 0)]["realized_pnl"].sum())
        stcg = group[(group["tax_type"] == "STCG") & (group["realized_pnl"] > 0)]["realized_pnl"].sum()
        ltcg = group[(group["tax_type"] == "LTCG") & (group["realized_pnl"] > 0)]["realized_pnl"].sum()

        net_stcl = max(0, stcl - stcg)
        net_ltcl = max(0, ltcl - ltcg)

        if net_stcl == 0 and net_ltcl == 0:
            continue

        # Carry forward expiry: loss in FY 20XX-YY expires after FY 20(XX+8)-YY
        try:
            fy_start_year = int(fy.split()[1].split("-")[0])
            expiry_year = fy_start_year + 8
            expires = f"FY {expiry_year}-{str(expiry_year + 1)[-2:]}"
        except Exception:
            expires = "Unknown"

        status = "Active" if fy <= current_fy else "Future"

        rows.append({
            "fy": fy,
            "net_stcl": round(net_stcl, 2),
            "net_ltcl": round(net_ltcl, 2),
            "expires_after_fy": expires,
            "status": status,
        })

    return pd.DataFrame(rows).sort_values("fy").reset_index(drop=True)


# ---------------------------------------------------------------------------

def portfolio_summary(holdings_df: pd.DataFrame) -> dict:
    """High-level portfolio summary card values."""
    if holdings_df is None or holdings_df.empty:
        return {}

    invested = holdings_df["invested_value"].sum()
    current = holdings_df["current_value"].sum()
    pnl = current - invested
    pnl_pct = (pnl / invested * 100) if invested > 0 else 0.0

    return {
        "invested": round(invested, 2),
        "current": round(current, 2),
        "unrealized_pnl": round(pnl, 2),
        "unrealized_pnl_pct": round(pnl_pct, 2),
        "num_stocks": int(holdings_df["symbol"].nunique()),
    }


# ---------------------------------------------------------------------------
# Dividend analytics
# ---------------------------------------------------------------------------

def dividend_summary(div_df: pd.DataFrame) -> dict:
    """
    Returns:
      - total_income: float  (sum of all Net Dividend Amount)
      - num_stocks: int
      - per_company: DataFrame [symbol, total_dividend]
      - monthly: DataFrame [month (Period), total_dividend]
    """
    if div_df is None or div_df.empty:
        return {
            "total_income": 0.0, "num_stocks": 0,
            "per_company": pd.DataFrame(), "monthly": pd.DataFrame(),
        }

    total = float(div_df["net_dividend_amount"].sum())
    num_stocks = int(div_df["symbol"].nunique())

    per_company = (
        div_df.groupby("symbol", as_index=False)["net_dividend_amount"]
        .sum()
        .rename(columns={"net_dividend_amount": "total_dividend"})
        .sort_values("total_dividend", ascending=False)
        .reset_index(drop=True)
    )

    monthly = div_df.copy()
    monthly["month"] = monthly["ex_date"].dt.to_period("M")
    monthly = (
        monthly.groupby("month", as_index=False)["net_dividend_amount"]
        .sum()
        .rename(columns={"net_dividend_amount": "total_dividend"})
        .sort_values("month")
        .reset_index(drop=True)
    )

    return {
        "total_income": total,
        "num_stocks": num_stocks,
        "per_company": per_company,
        "monthly": monthly,
    }


def dividend_tds_summary(div_df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns per-company TDS summary.
    TDS is applicable at 10% when total dividend from a company in the FY > ₹5,000.

    Columns: symbol, total_dividend, tds_applicable, tds_amount
    """
    if div_df is None or div_df.empty:
        return pd.DataFrame(
            columns=["symbol", "total_dividend", "tds_applicable", "tds_amount"]
        )

    per_company = (
        div_df.groupby("symbol", as_index=False)["net_dividend_amount"]
        .sum()
        .rename(columns={"net_dividend_amount": "total_dividend"})
    )

    TDS_THRESHOLD = 5000.0
    TDS_RATE = 0.10

    per_company["tds_applicable"] = per_company["total_dividend"] > TDS_THRESHOLD
    per_company["tds_amount"] = per_company.apply(
        lambda r: round(r["total_dividend"] * TDS_RATE, 2) if r["tds_applicable"] else 0.0,
        axis=1,
    )

    return per_company.sort_values("total_dividend", ascending=False).reset_index(drop=True)


def dividend_tax_estimate(div_df: pd.DataFrame, slab_rate: float = 0.30) -> dict:
    """
    Estimate income tax on dividend income.
    Dividends are taxed as 'Income from Other Sources' at the assessee's slab rate.

    Returns:
      - total_income: float
      - estimated_tax: float  (total_income * slab_rate)
      - tds_total: float      (total TDS already deducted by companies)
      - balance_tax: float    (estimated_tax - tds_total; can be negative if TDS > estimate)
    """
    total_income = float(div_df["net_dividend_amount"].sum()) if div_df is not None and not div_df.empty else 0.0
    tds_df = dividend_tds_summary(div_df)
    tds_total = float(tds_df["tds_amount"].sum()) if not tds_df.empty else 0.0
    estimated_tax = round(total_income * slab_rate, 2)
    balance_tax = round(estimated_tax - tds_total, 2)

    return {
        "total_income": round(total_income, 2),
        "slab_rate": slab_rate,
        "estimated_tax": estimated_tax,
        "tds_total": round(tds_total, 2),
        "balance_tax": balance_tax,
    }
