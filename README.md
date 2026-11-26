# Jihad AI Trader

A beginner-friendly, signal-only Forex/Gold market analysis dashboard using Python + Streamlit. It does **not** connect to a broker or place trades.


## Markets and indicators
- EUR/USD (`EURUSD=X`)
- GBP/USD (`GBPUSD=X`)
- XAU/USD Gold (`XAUUSD=X`)
- 5-minute and 15-minute candles
- EMA 9, EMA 21, RSI 14, MACD (12,26,9), ATR 14 (for suggested risk levels)
- BUY / SELL / WAIT, indicator-score directional strength, trend, reference entry, suggested SL/TP
- Rejects insufficient or stale data

Data is provided through Yahoo Finance using `yfinance`. Symbol coverage, intraday history, delays, and data quality can vary. Check whether each symbol is returning usable data.

## Setup (Windows / Mac / Linux)
1. Install Python 3.10 or newer from https://www.python.org/downloads/ . On Windows, tick **Add Python to PATH** during installation.
2. Download/unzip this project folder.
3. Open a terminal/Command Prompt inside the project folder.
4. Create a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - Mac/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Start the dashboard: `streamlit run app.py`
7. Streamlit opens a local web page. On a phone, you can access it on the same Wi-Fi using the computer's local network IP if you run `streamlit run app.py --server.address 0.0.0.0`; configure your firewall safely.

## Android beginner route
The easiest way is to use a PC or cloud Python environment to run Streamlit. On Android, coding environments such as Termux may work but setup is more involved. The dashboard itself is mobile-friendly once hosted and opened in your browser.

## Signal logic (transparent, not a prediction guarantee)
A simple score combines:
- EMA9 above/below EMA21: ±1
- RSI14 above 55/below 45: ±0.5
- MACD above/below its signal line: ±0.5

BUY/SELL strength percentages are a normalized indicator score and are **not** statistical win probabilities. A BUY or SELL is issued only when the score reaches a directional threshold; otherwise WAIT. Suggested SL and TP use ATR multiples (1.5x ATR stop, 2x ATR target), which are illustrative and should be adjusted to risk tolerance and market conditions.

## Important
- No broker credentials, API keys, or order execution are used.
- No signal guarantees profit. This is an educational prototype, not financial advice.
- Data may be delayed, unavailable, or inaccurate. The app checks candle freshness and stops presenting signals if the latest candle is stale.
