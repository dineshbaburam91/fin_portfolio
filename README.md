# 📊 Zerodha Portfolio Review Dashboard

A local web dashboard that parses your Zerodha statement files and gives you a full portfolio breakdown — holdings, realized P&L (STCG/LTCG), trade history, and concentration analysis.

---

## Prerequisites

- **Python 3.8+** — check with `python3 --version`
- A Zerodha account with at least one of:
  - **Tradebook** CSV (trade-by-trade history)
  - **P&L Statement** CSV or XLSX (realized gains/losses)
  - **Holdings** CSV (current portfolio snapshot)

> Download your statements from [Zerodha Console → Reports](https://console.zerodha.com/reports/tradebook).

---

## Setup & Installation

### 1. Clone / navigate to the project folder

```bash
cd /path/to/fin_portfolio
```

### 2. (Optional but recommended) Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip3 install -r requirements.txt
```

---

## Run the Server

```bash
python3 app.py
```

You should see:

```
Dash is running on http://0.0.0.0:8050/
 * Serving Flask app 'app'
 * Debug mode: on
```

Open your browser and go to:

```
http://localhost:8050
```

Press **Ctrl + C** in the terminal to stop the server.

---

## How to Use

1. **Upload your files** in the top section:
   - Drag & drop or click to browse for each file type.
   - You can upload one, two, or all three files — each tab only needs its relevant file.

2. **Browse the tabs:**

   | Tab | Required File | What you see |
   |---|---|---|
   | 📈 **Holdings** | Holdings CSV | Summary cards, invested vs current value chart, full table |
   | 💰 **Realized P&L** | P&L Statement | STCG/LTCG totals, estimated tax, per-stock breakdown |
   | 🔄 **Trade History** | Tradebook CSV | Monthly buy/sell frequency, volume charts, trade log |
   | 🎯 **Concentration** | Holdings CSV | Sector pie chart, stock treemap, top-20 allocation bar |

3. **Interact with charts** — hover for values, click legend items to toggle series, zoom in/out.

4. **Filter & sort tables** — each data table supports column filtering and sorting.

> ⚠️ All processing happens locally in your browser session. No data is sent to any external server.

---

## Project Structure

```
myprofolio/
├── app.py                   # Dash app entry point
├── parser.py                # Zerodha file parsers (Tradebook / P&L / Holdings)
├── analytics.py             # STCG/LTCG, concentration, trade frequency logic
├── requirements.txt         # Python dependencies
├── components/
│   ├── upload.py            # File-upload UI cards
│   ├── holdings.py          # Holdings chart + table
│   ├── pnl.py               # Realized P&L charts + table
│   ├── trades.py            # Trade frequency/volume charts + table
│   └── concentration.py     # Sector pie + stock treemap
├── assets/
│   └── style.css            # Dark dashboard theme
└── data/                    # (Optional) place statement files here
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip3: command not found` | Use `python3 -m pip install -r requirements.txt` |
| `Port 8050 already in use` | Kill the existing process or run on a different port: `python3 app.py --port 8051` *(edit `app.py` `port=` value)* |
| File upload shows ❌ error | Check the file is a valid Zerodha export; try re-downloading from Console |
| Missing columns error | Zerodha occasionally changes column names — open an issue or check `parser.py` |
| Charts appear blank | Make sure the correct file type is uploaded for that tab |
