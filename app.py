import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timezone

st.set_page_config(page_title="Jihad AI Trader", page_icon="📈", layout="wide")

MARKETS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "XAU/USD (Gold)": "XAUUSD=X",
}
TIMEFRAMES = {"5 minutes": "5m", "15 minutes": "15m"}

st.title("📈 Jihad AI Trader")
st.caption("Market analysis only · No broker connection · No automatic trading")

with st.sidebar:
    st.header("Settings")
    market = st.selectbox("Market", list(MARKETS))
    timeframe_label = st.selectbox("Timeframe", list(TIMEFRAMES))
    timeframe = TIMEFRAMES[timeframe_label]
    refresh = st.button("🔄 Refresh market data", use_container_width=True)
    st.markdown("---")
    st.markdown("**Indicators**: EMA 9 / EMA 21 · RSI 14 · MACD")
    st.markdown("**Signal model**: trend + momentum agreement")

@st.cache_data(ttl=45, show_spinner=False)
def get_data(symbol: str, interval: str):
    # Intraday Yahoo Finance data. For 5m/15m, request a recent window.
    df = yf.download(symbol, period="5d", interval=interval, auto_adjust=False,
                    progress=False, threads=False)
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    needed = ["Open", "High", "Low", "Close", "Volume"]
    df = df[[c for c in needed if c in df.columns]].copy()
    df = df.dropna(subset=["Close"])
    return df

if refresh:
    get_data.clear()


def indicators(df):
    out = df.copy()
    close = out["Close"].astype(float)
    out["EMA9"] = close.ewm(span=9, adjust=False).mean()
    out["EMA21"] = close.ewm(span=21, adjust=False).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    out["RSI14"] = 100 - (100 / (1 + rs))
    # MACD (12,26,9)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    out["MACD"] = ema12 - ema26
    out["MACD_signal"] = out["MACD"].ewm(span=9, adjust=False).mean()
    out["MACD_hist"] = out["MACD"] - out["MACD_signal"]
    # ATR(14), for suggested risk levels
    prev_close = close.shift(1)
    tr = pd.concat([out["High"] - out["Low"], (out["High"] - prev_close).abs(),
                   (out["Low"] - prev_close).abs()], axis=1).max(axis=1)
    out["ATR14"] = tr.rolling(14).mean()
    return out


def analyze(df):
    if len(df) < 35:
        return None, "Not enough candles to calculate indicators (need at least 35)."
    d = indicators(df)
    row = d.iloc[-1]
    vals = [row.get("EMA9"), row.get("EMA21"), row.get("RSI14"), row.get("MACD"),
            row.get("MACD_signal"), row.get("ATR14")]
    if any(pd.isna(x) for x in vals):
        return None, "Indicator data is incomplete. Please refresh later."

    # Weighted directional score: EMA trend, RSI momentum, MACD momentum.
    score = 0.0
    score += 1.0 if row.EMA9 > row.EMA21 else -1.0
    score += 0.5 if row.RSI14 > 55 else (-0.5 if row.RSI14 < 45 else 0)
    score += 0.5 if row.MACD > row.MACD_signal else (-0.5 if row.MACD < row.MACD_signal else 0)
    # Convert directional score into transparent, non-probability strength percentages.
    buy_strength = int(round(50 + score * 12.5))
    sell_strength = 100 - buy_strength
    signal = "BUY" if score >= 1.0 else ("SELL" if score <= -1.0 else "WAIT")
    trend = "Bullish" if row.EMA9 > row.EMA21 else "Bearish" if row.EMA9 < row.EMA21 else "Neutral"
    entry = float(row.Close)
    atr = float(row.ATR14)
    if signal == "BUY":
        sl, tp = entry - 1.5 * atr, entry + 2.0 * atr
    elif signal == "SELL":
        sl, tp = entry + 1.5 * atr, entry - 2.0 * atr
    else:
        sl, tp = np.nan, np.nan
    return {
        "data": d, "signal": signal, "trend": trend,
        "buy_strength": buy_strength, "sell_strength": sell_strength,
        "entry": entry, "sl": sl, "tp": tp, "rsi": float(row.RSI14),
        "ema9": float(row.EMA9), "ema21": float(row.EMA21),
        "macd": float(row.MACD), "macd_signal": float(row.MACD_signal),
        "atr": atr, "last_time": d.index[-1],
    }, None


def is_stale(last_time, interval):
    # Conservative tolerance: timeframe plus 3 minutes. Convert timestamp to UTC.
    now = pd.Timestamp.now(tz="UTC")
    ts = pd.Timestamp(last_time)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    allowed_minutes = (5 if interval == "5m" else 15) + 3
    return (now - ts) > pd.Timedelta(minutes=allowed_minutes), ts


with st.spinner("Loading market candles..."):
    raw = get_data(MARKETS[market], timeframe)

if raw.empty:
    st.error("ডাটা পাওয়া যায়নি। কিছুক্ষণ পর Refresh করে দেখো, অথবা provider-এর symbol/data availability পরীক্ষা করো।")
    st.stop()

result, error = analyze(raw)
if error:
    st.warning(error)
    st.stop()

stale, last_utc = is_stale(result["last_time"], timeframe)
if stale:
    st.error(f"ডাটা পুরোনো (stale): সর্বশেষ candle {last_utc.strftime('%Y-%m-%d %H:%M UTC')}। এই অবস্থায় signal দেখানো নিরাপদ নয়।")
    st.stop()

# Dashboard header metrics
c1, c2, c3 = st.columns(3)
c1.metric("Market", market)
c2.metric("Timeframe", timeframe_label)
c3.metric("Latest candle (UTC)", last_utc.strftime("%Y-%m-%d %H:%M"))

signal = result["signal"]
if signal == "BUY":
    st.success("SIGNAL: BUY  ·  bullish conditions are stronger")
elif signal == "SELL":
    st.error("SIGNAL: SELL  ·  bearish conditions are stronger")
else:
    st.warning("SIGNAL: WAIT  ·  indicators are mixed or weak")

left, right = st.columns(2)
with left:
    st.subheader("Directional strength")
    st.metric("BUY strength", f"{result['buy_strength']}%")
    st.progress(result["buy_strength"] / 100)
    st.metric("SELL strength", f"{result['sell_strength']}%")
    st.progress(result["sell_strength"] / 100)
    st.caption("These are indicator-score strengths, NOT probabilities of profit or win rates.")
with right:
    st.subheader("Trade plan (suggestions only)")
    st.metric("Trend", result["trend"])
    st.metric("Reference entry", f"{result['entry']:.5f}")
    if signal != "WAIT":
        st.metric("Suggested Stop Loss", f"{result['sl']:.5f}")
        st.metric("Suggested Take Profit", f"{result['tp']:.5f}")
    else:
        st.info("WAIT signal: SL/TP not suggested until a directional signal appears.")

st.subheader("Indicator values")
ind_cols = st.columns(5)
ind_cols[0].metric("EMA 9", f"{result['ema9']:.5f}")
ind_cols[1].metric("EMA 21", f"{result['ema21']:.5f}")
ind_cols[2].metric("RSI 14", f"{result['rsi']:.1f}")
ind_cols[3].metric("MACD", f"{result['macd']:.5f}")
ind_cols[4].metric("MACD Signal", f"{result['macd_signal']:.5f}")

chart = result["data"].tail(80)
st.subheader("Price and EMA chart")
chart_df = chart[["Close", "EMA9", "EMA21"]].rename(columns={"Close": "Price"})
st.line_chart(chart_df)

st.subheader("Recent candles")
st.dataframe(raw.tail(12).sort_index(ascending=False), use_container_width=True)

st.markdown("---")
st.warning("Risk warning: Forex and gold trading can cause rapid losses. Signals can be wrong, delayed, or affected by news, spread, slippage, and market volatility. This tool does not guarantee profit and is not financial advice. Test in a demo account; never risk money you cannot afford to lose.")
st.caption("Data source: Yahoo Finance via yfinance (availability and delay can vary). This is an educational prototype; confirm prices with your own trading platform before making decisions.")
