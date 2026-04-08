# Zerodha Portfolio Review Skill

> **Copilot skill instructions** — When this file is loaded, analyse the user's Zerodha portfolio
> data and produce structured recommendations following the framework below.
> Also readable as a standalone portfolio review SOP.

---

## 1. Context & Data Sources

This skill works with three Zerodha statement files exported from
[Console → Reports](https://console.zerodha.com/reports/tradebook):

| File | Key Columns | Used For |
|---|---|---|
| **Holdings CSV** | symbol, quantity, avg_price, ltp | Current portfolio value, allocation, unrealized P&L |
| **P&L Statement** (CSV/XLSX) | symbol, buy_date, sell_date, quantity, buy_price, sell_price, realized_pnl | Realized gains, STCG/LTCG classification, tax planning |
| **Tradebook CSV** | trade_date, symbol, trade_type, quantity, price | Trading behaviour, frequency, turnover |

When the user shares file paths or pastes data, parse them using `parser.py`
(already in this project). If data is unavailable, ask the user to upload files
via the dashboard (`python3 app.py` → http://localhost:8050) and come back with
the JSON/CSV output.

---

## 2. Portfolio Health Checklist

Run through every item below before making recommendations.
Flag each as ✅ Healthy / ⚠️ Caution / 🚨 Action Required.

### 2.1 Diversification
| Check | Healthy | Caution | Action Required |
|---|---|---|---|
| Single stock weight | < 10% | 10–20% | > 20% |
| Top-3 stocks combined | < 30% | 30–50% | > 50% |
| Number of sectors | ≥ 5 | 3–4 | ≤ 2 |
| Single sector weight | < 25% | 25–40% | > 40% |
| Number of holdings | 10–25 | 5–9 or 26–40 | < 5 or > 40 |

### 2.2 Profitability
| Check | Healthy | Caution | Action Required |
|---|---|---|---|
| Unrealized P&L overall | > 0% | –5% to 0% | < –5% |
| % holdings in loss | < 20% | 20–40% | > 40% |
| Realized P&L (current FY) | Positive | Small loss | Large loss |
| Win rate (closed trades) | > 55% | 45–55% | < 45% |

### 2.3 Trading Behaviour
| Check | Healthy | Caution | Action Required |
|---|---|---|---|
| Avg holding period | > 6 months | 1–6 months | < 1 month (over-trading) |
| Monthly trade count | < 20 | 20–50 | > 50 |
| LTCG : STCG ratio | > 60 : 40 | 40 : 60 | < 30 : 70 |
| Turnover vs portfolio size | < 2× / yr | 2–5× / yr | > 5× / yr |

### 2.4 Tax Efficiency
- **STCG** (held < 1 year) taxed at **15%** flat.
- **LTCG** (held ≥ 1 year) taxed at **10%** on gains **above ₹1 lakh** per FY.
- Flag any positions approaching the 1-year mark where harvesting LTCG instead
  of STCG would save significant tax.
- If total STCG is large, check if any loss positions can be harvested to offset.

---

## 3. Stock Analysis Framework

For each stock in the portfolio (and for new recommendation candidates),
evaluate the following dimensions:

### 3.1 Fundamental Score (0–5)
| Criterion | 2 pts | 1 pt | 0 pts |
|---|---|---|---|
| Revenue growth (3-yr CAGR) | > 15% | 5–15% | < 5% |
| Net profit margin | > 15% | 5–15% | < 5% |
| Debt-to-equity | < 0.3 | 0.3–1.0 | > 1.0 |
| Return on Equity (ROE) | > 18% | 12–18% | < 12% |
| Promoter holding | > 50% | 35–50% | < 35% |

> **Score ≥ 4**: Strong fundamental | **2–3**: Moderate | **< 2**: Weak

### 3.2 Valuation Signal
- **P/E vs sector median**: < 0.8× sector P/E → undervalued; > 1.5× → expensive
- **P/B ratio**: < 1 for value stocks; use PEG (P/E ÷ growth) < 1 for growth stocks
- **EV/EBITDA**: < 10 generally attractive for non-financial stocks

### 3.3 Technical / Momentum Signal (use LTP vs moving averages if available)
- LTP > 200-DMA → uptrend (bullish)
- LTP < 200-DMA → downtrend (caution)
- 52-week position: near high (momentum) vs near low (value opportunity or value trap)
- RSI 40–60 → neutral; > 70 → overbought; < 30 → oversold / potential reversal

### 3.4 Catalyst Check
Before recommending a stock, identify at least one near-term or structural catalyst:
- Earnings acceleration / beat expectations
- Sector tailwind (policy, demand cycle)
- New product / market expansion
- Valuation re-rating story
- Management change or turnaround

---

## 4. Recommendation Types

### 4.1 BUY (New Position)
Recommend adding a new stock when:
- Fundamental score ≥ 3
- Valuation is fair-to-cheap (P/E < sector median × 1.2)
- At least one identifiable catalyst
- Adding it improves sector diversification (fills an underweight sector)
- Suggested position size: **5–8%** of portfolio for high conviction; **2–4%** for exploratory

### 4.2 ADD (Increase Existing Position)
Recommend increasing an existing holding when:
- Stock is already in the healthy list (fundamental + valuation OK)
- Current weight < 8% and portfolio can absorb more concentration
- Price has pulled back ≥ 10% from recent high without fundamental deterioration

### 4.3 HOLD
Recommend holding when:
- No strong buy or sell signal
- Approaching 1-year mark (potential LTCG benefit within 1–3 months)
- Stock is in a sideways consolidation with intact fundamentals

### 4.4 REDUCE (Partial Sell)
Recommend partial reduction when:
- Single stock weight > 15% (trim to ≤ 10%)
- Sector overweight > 35% (rebalance)
- Unrealized gain is large AND holding period is just past 1 year (harvest LTCG at 10%)

### 4.5 EXIT (Full Sell)
Recommend full exit when:
- Fundamental score < 2 AND the thesis has broken
- Stock is down > 20% from cost AND no recovery catalyst
- Better alternative available in the same sector with significantly better metrics
- Tax-loss harvesting: loss position with no recovery thesis — crystallize to offset STCG

---

## 5. Sector Rotation Guidance

Use these sector-cycle signals to tilt recommendations:

| Economic Phase | Overweight | Underweight |
|---|---|---|
| Early recovery | Banking, Auto, Real Estate, Consumer Discretionary | FMCG, IT services |
| Mid-cycle expansion | IT, Industrials, Pharma, Capital Goods | Utilities, Telecom |
| Late cycle / peak | Energy, Metals, FMCG, Healthcare | Auto, Real Estate |
| Slowdown / recession | FMCG, Pharma, IT (export), Utilities | Banking, Auto, Metals |

Always cross-reference with current RBI rate cycle and India GDP trend.

---

## 6. Output Format

When producing a portfolio review, always output in this structure:

```
## Portfolio Review — [Date]

### 📊 Health Summary
[One paragraph: overall portfolio score, top 3 strengths, top 3 risks]

### 🚦 Health Checklist
[Table from Section 2 with ✅/⚠️/🚨 for each item]

### 🔍 Holdings Analysis
[Table: Symbol | Weight% | Avg Cost | LTP | P&L% | Signal | Notes]

### 💡 Recommendations

#### BUY / ADD
| # | Stock | Reason | Target Weight | Entry Zone | Stop Loss | Time Horizon |
|---|---|---|---|---|---|---|

#### HOLD
| # | Stock | Reason | Review Trigger |
|---|---|---|---|

#### REDUCE / EXIT
| # | Stock | Reason | Action | Tax Note |
|---|---|---|---|---|

### 🧾 Tax Planning Notes
[STCG/LTCG totals, estimated liability, harvest opportunities]

### 📈 Watchlist (not yet in portfolio)
[Up to 5 stocks worth monitoring with brief thesis for each]
```

---

## 7. Caveats & Disclaimers

- **This is not SEBI-registered investment advice.** All recommendations are
  analytical suggestions based on the data provided.
- Stock prices, valuations, and fundamentals change — always verify with latest
  data from NSE/BSE, Screener.in, or Ticker Tape before acting.
- Tax rules quoted are for **Indian residents under the current Finance Act**.
  Consult a CA for your specific situation.
- Sector weightings in `analytics.py` use a static mapping; stocks not in the map
  are tagged "Others". Update `SECTOR_MAP` in `analytics.py` for accuracy.
- Past portfolio performance does not guarantee future returns.

---

## 8. Quick-Start Commands

```bash
# Start the dashboard
cd myprofolio
python3 app.py
# Open http://localhost:8050 → upload files → review charts

# Ask Copilot to review your portfolio after uploading
# (in GitHub Copilot CLI with this skill loaded):
# "Review my portfolio and recommend stocks"
# "Show me my long-term and short-term profit analysis"
```

---

## 9. Long-Term vs Short-Term Profit Analysis Skill

> **When asked** "show me my STCG/LTCG analysis", "long-term profit analysis", or
> "short-term profit breakdown" — execute every step in this section in order.

### Step 1 — Load P&L Data

```python
from parser import parse_pnl
from analytics import (
    fy_pnl_breakdown, stcg_ltcg_summary, tax_efficiency_score,
    ltcg_harvest_candidates, unrealized_stcg_at_risk, stcg_offset_candidates,
)

pnl_df      = parse_pnl(contents, filename)       # from uploaded P&L statement
holdings_df = parse_holdings(contents, filename)  # from uploaded Holdings CSV
tradebook_df = parse_tradebook(contents, filename) # from uploaded Tradebook CSV
```

### Step 2 — Classify Each Trade

Every closed trade is classified by holding period:

| Classification | Holding Period | Tax Rate (India) | Notes |
|---|---|---|---|
| **STCG** (Short-Term Capital Gain) | < 365 days | **15% flat** | No exemption |
| **LTCG** (Long-Term Capital Gain) | ≥ 365 days | **10%** | First ₹1 lakh exempt per FY |

```python
# parser.py already adds tax_type column:
pnl_df["tax_type"] = pnl_df["holding_days"].apply(
    lambda d: "LTCG" if pd.notna(d) and d >= 365 else "STCG"
)
```

### Step 3 — Current FY Summary

```python
result = stcg_ltcg_summary(pnl_df)
# result keys: total_realized, stcg, ltcg, by_stock, tax_type_series
```

Report the following values:

| Metric | Formula |
|---|---|
| Total Realized P&L | `stcg + ltcg` |
| STCG | Sum of gains on trades held < 1 year |
| LTCG | Sum of gains on trades held ≥ 1 year |
| Estimated STCG Tax | `max(0, STCG) × 15%` |
| Estimated LTCG Tax | `max(0, LTCG − ₹1,00,000) × 10%` |
| Net After Tax | `Total − STCG Tax − LTCG Tax` |
| Effective Tax Rate | `Total Tax / Total Gains × 100` |

### Step 4 — Year-wise Trend (FY Breakdown)

```python
fy_df = fy_pnl_breakdown(pnl_df)
# columns: fy, STCG, LTCG, total_realized, stcg_tax, ltcg_tax, net_after_tax
```

For each financial year, present a table and describe the trend:
- Is LTCG growing relative to STCG? (sign of maturing, long-term investment style)
- Is effective tax rate declining year-over-year? (tax efficiency improving)
- Any FY with a net realized loss that could carry forward?

### Step 5 — Tax Efficiency Score

```python
scores = tax_efficiency_score(pnl_df, holdings_df, tradebook_df)
```

| Score | Label | What it means |
|---|---|---|
| 70–100 | 🟢 Excellent | Most gains are LTCG; low effective tax rate |
| 40–69 | 🟡 Moderate | Mix of STCG/LTCG; room for improvement |
| 0–39 | 🔴 Needs Attention | Heavy STCG; high effective tax rate |

Key driver: **LTCG ratio** = LTCG / Total Gains. Every 1% shift from STCG to LTCG
saves approximately 5% in taxes on that portion.

### Step 6 — LTCG Harvest Opportunities

```python
harvest = ltcg_harvest_candidates(holdings_df, tradebook_df, days_window=30)
# Returns positions becoming LTCG within 30 days
```

For each candidate, calculate and show:
- Days remaining to LTCG conversion
- Tax saved by waiting: `(STCG Tax if sold today) − (LTCG Tax after waiting)`
- Recommendation: **HOLD** if tax saving > ₹1,000 and no adverse fundamentals

```
Harvest Rule: If (days_to_ltcg ≤ 30) AND (tax_saving > ₹1,000) → HOLD for LTCG
```

### Step 7 — Unrealized STCG-at-Risk

```python
stcg_risk = unrealized_stcg_at_risk(holdings_df, tradebook_df)
```

These are profitable open positions < 1 year old that would generate STCG if sold.

For each:
- Show estimated STCG tax if sold today
- Flag positions where tax saving by waiting (days to LTCG) is significant
- Decision framework:

```
If days_to_ltcg > 120 days: Evaluate fundamentals; don't wait just for tax
If days_to_ltcg 30–120 days: Consider holding if fundamentals are intact
If days_to_ltcg < 30 days: Strong case to hold for LTCG
```

### Step 8 — Tax-Loss Harvesting (STCG Offset)

```python
offset = stcg_offset_candidates(pnl_df, holdings_df)
```

Loss positions that can be sold to offset realized STCG:

```
STCG Offset Rule:
  If (realized_stcg > 0) AND (open loss positions exist):
    Sell loss position → crystallize loss → offset against STCG
    Tax saved = min(loss, realized_stcg) × 15%
    Re-buy after 30 days to maintain exposure (wash-sale caution)
```

> **Note**: India does not have a formal wash-sale rule, but avoid same-day
> repurchase to ensure the loss is recognized in the same FY.

### Step 9 — Profit Analysis Output Template

Produce the following structured report:

```
## 📊 Long-Term vs Short-Term Profit Analysis
**Period**: [Current FY or user-specified range]

### Summary
| Metric | Value |
|---|---|
| Total Realized P&L | ₹X |
| Short-Term (STCG) | ₹X |
| Long-Term (LTCG) | ₹X |
| Est. STCG Tax @15% | ₹X |
| Est. LTCG Tax @10% | ₹X |
| Net After Tax | ₹X |
| Effective Tax Rate | X% |
| Tax Efficiency Score | X/100 |

### 📅 Year-wise STCG vs LTCG Trend
[Table with FY, STCG, LTCG, Total, Tax, Net After Tax]
[Commentary on trend direction]

### ⏳ LTCG Harvest Opportunities (act within 30 days)
[Table: Symbol | Days to LTCG | Tax Saving | Recommendation]

### ⚠️ STCG-at-Risk Open Positions
[Table: Symbol | Days Held | Unrealized Gain | Est. STCG Tax | Action]

### 🔄 Tax-Loss Harvesting Candidates
[Table: Symbol | Unrealized Loss | STCG Offset | Tax Saved | Action]

### 💡 Top Actions to Improve Tax Efficiency
1. [Specific action with ₹ impact]
2. ...
```

---

## 10. Tax Loss Harvesting (TLH) Skill

> **When asked** "tax loss harvesting", "TLH analysis", "which losses should I sell",
> or "how can I reduce my tax" — execute every step in this section in order.

### Background: Indian Capital Loss Offset Rules

```
┌────────────────────────────────────────────────────────────────────────┐
│  STCL (Short-Term Capital Loss)                                         │
│    → Offsets STCG first (saves 15%)                                     │
│    → Residual offsets LTCG (saves 10%)                                  │
│    → Any remainder carries forward 8 assessment years                   │
│                                                                          │
│  LTCL (Long-Term Capital Loss)                                           │
│    → Offsets LTCG ONLY (saves 10% on amounts above ₹1L)                │
│    → Cannot offset STCG                                                  │
│    → Any remainder carries forward 8 assessment years                   │
│                                                                          │
│  Priority of set-off (most tax-efficient first):                        │
│    1. STCL against STCG   (saves 15% per ₹)                            │
│    2. Residual STCL vs LTCG (saves 10% per ₹)                          │
│    3. LTCL against LTCG   (saves 10% per ₹, above ₹1L exempt)         │
└────────────────────────────────────────────────────────────────────────┘
```

**Key tax rates (India — Equity):**
| Type | Rate | Exemption |
|---|---|---|
| STCG | 15% flat | None |
| LTCG | 10% | First ₹1,00,000 per FY |
| STCL carry-forward | — | 8 AYs (can offset STCG + LTCG) |
| LTCL carry-forward | — | 8 AYs (can offset LTCG only) |

---

### Step 1 — Load Data and Classify Open Positions

```python
from analytics import tlh_full_analysis, tlh_impact_summary, loss_carry_forward

candidates  = tlh_full_analysis(pnl_df, holdings_df, tradebook_df)
impact      = tlh_impact_summary(pnl_df, holdings_df, tradebook_df)
carry_fwd   = loss_carry_forward(pnl_df)
```

Each open loss position is classified:
- **STCL** if held < 365 days (can offset STCG + LTCG)
- **LTCL** if held ≥ 365 days (can offset LTCG only)

---

### Step 2 — Compute Current FY Tax Baseline (Before TLH)

Using realized P&L from the current FY:

```
Gross STCG           ₹X
− Realized STCL      ₹Y
= Net STCG           ₹Z   → Tax = Z × 15%

Gross LTCG           ₹A
− Realized LTCL      ₹B
− Residual STCL      ₹C
= Net LTCG           ₹D   → Tax = max(0, D − ₹1L) × 10%

Total Tax Before TLH = STCG Tax + LTCG Tax
```

---

### Step 3 — Priority Rank Open Loss Positions

```python
# candidates DataFrame columns:
# priority_rank, symbol, loss_type, realizable_loss,
# stcg_offset_benefit, ltcg_offset_benefit, total_tax_saving
```

Priority ranking logic (harvest in this order):
1. **STCL positions with high total_tax_saving** — offsets costly STCG first
2. **STCL positions offsetting LTCG** — less efficient but still valuable
3. **LTCL positions** — only useful if you have remaining LTCG exposure

**Harvest rule per position:**
```
Harvest if:
  total_tax_saving > ₹500   AND
  NOT approaching LTCG mark (days_to_ltcg > 30 if in loss — edge case)
  AND fundamentals are broken (no recovery thesis)
```

---

### Step 4 — Compute Tax After TLH

```python
impact = tlh_impact_summary(pnl_df, holdings_df, tradebook_df)

# Key fields:
# before_total_tax   — current liability
# after_total_tax    — liability after harvesting ALL candidates
# total_saving       — gross tax saving
# carry_fwd_stcl     — residual STCL that carries forward
# carry_fwd_ltcl     — residual LTCL that carries forward
```

Present the before/after comparison and the saving:
```
Before TLH:  STCG Tax ₹X  +  LTCG Tax ₹Y  =  ₹Z
After  TLH:  STCG Tax ₹A  +  LTCG Tax ₹B  =  ₹C
Saving:  ₹(Z − C)
Carry-Forward STCL: ₹ (offsets future STCG/LTCG for up to 8 years)
Carry-Forward LTCL: ₹ (offsets future LTCG for up to 8 years)
```

---

### Step 5 — Wash-Sale & Re-Entry Guidance

India has **no formal wash-sale rule** (unlike the US), but follow these best practices:

| Scenario | Guidance |
|---|---|
| Want to maintain market exposure | Sell the loss stock; re-buy the same stock after **T+1 settlement** on the next trading day. Loss is still recognized. |
| Equivalent exposure | Sell loss stock; immediately buy a similar stock in the same sector (e.g., HDFC Bank → ICICI Bank). No waiting required. |
| Same-day repurchase | **Avoid**: intraday buy + sell at loss may be treated as speculative by some ITR assessors. |
| FY deadline | Losses must be booked **before 31 March** to be eligible in the current FY ITR. |

---

### Step 6 — Carry-Forward Loss Tracker

```python
carry_fwd = loss_carry_forward(pnl_df)
# columns: fy, net_stcl, net_ltcl, expires_after_fy, status
```

- List all FYs with residual losses not yet fully offset
- Flag losses expiring within the next 2 FYs (use them or lose them)
- Remind user to declare losses in ITR every year (even if no tax liability) to preserve carry-forward eligibility

```
⚠️ WARNING: Capital losses NOT declared in your ITR for the relevant FY
            CANNOT be carried forward. Always file ITR on time.
```

---

### Step 7 — TLH Checklist Before Executing

Before selling any position for tax-loss harvesting, verify:

- [ ] Loss is genuine — LTP is below your average cost
- [ ] Position has no imminent recovery catalyst (earnings, sector tailwind)
- [ ] Tax saving exceeds brokerage + STT cost of the transaction
- [ ] FY deadline: sell before 31 March to book loss in current FY
- [ ] Plan for re-entry if you want to maintain portfolio exposure

---

### Step 8 — TLH Action Plan Output Template

```
## 🌿 Tax Loss Harvesting Action Plan
**Date**: [Today's date]  |  **FY**: [Current FY]

### 💰 Tax Impact Summary
| Metric | Amount |
|---|---|
| Current Tax Liability | ₹X |
| Tax After Full TLH | ₹Y |
| Potential Saving | ₹Z |
| Carry-Forward STCL | ₹A (usable for 8 years) |
| Carry-Forward LTCL | ₹B (usable for 8 years) |

### 🏆 Priority Harvest Candidates (sell in this order)
| Rank | Symbol | Type | Loss (₹) | Tax Saving (₹) | Action |
|---|---|---|---|---|---|
| 1 | SYMBOL | STCL | ₹X | ₹Y | Sell all / Sell partial |
| ... |

### ⚠️ Positions to SKIP
[List any loss positions near LTCG mark or with recovery catalyst]

### 🔄 Re-Entry Recommendations
[Which harvested positions to re-buy, and when]

### 📋 Carry-Forward Loss History
[Table from loss_carry_forward(), highlight any expiring soon]

### ✅ Pre-Execution Checklist
[Checklist from Step 7 above, filled in]
```

---

### Step 9 — Caveats

- This analysis uses **unrealized P&L** from Holdings CSV and **trade dates** from Tradebook.
  Actual tax treatment depends on your complete ITR filing history.
- STT (Securities Transaction Tax) and brokerage reduce net saving — factor these in for small positions.
- For F&O, debt funds, and international funds, different tax rules apply — this skill covers **listed equity only**.
- Always consult a SEBI-registered CA or tax advisor before executing TLH trades.

