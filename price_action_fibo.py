# price_action_fibo.py
# Improved Fibonacci + Trendline + ATR TP/SL (pair-specific ATR multipliers)

import os, logging
from datetime import datetime
import numpy as np
import pandas as pd
import requests
import MetaTrader5 as mt5

logger = logging.getLogger("price_action_fibo")
logger.setLevel(logging.INFO)

# ---------- Config ----------
LEFT_BARS = 10
RIGHT_BARS = 5
ATR_PERIOD = 14
# pair-specific multipliers (SL = ATR * SL_MULT[pair], TP = ATR * TP_MULT[pair])
SL_MULT = {"XAUUSD": 1.5, "EURUSD": 1.0, "GBPUSD": 1.2, "USDJPY": 0.8}
TP_MULT = {"XAUUSD": 3.0, "EURUSD": 2.0, "GBPUSD": 2.4, "USDJPY": 1.6}
DEFAULT_SL_MULT = 1.2
DEFAULT_TP_MULT = 2.0
FIB_LOW = 0.382
FIB_HIGH = 0.618
MIN_CANDLES = 60

# ---------------- helpers: MT5 ----------------
def get_mt5_data(symbol="XAUUSD", timeframe=mt5.TIMEFRAME_M15, num_candles=500):
    if not mt5.initialize():
        logger.error("MT5 initialize failed: %s", mt5.last_error())
        return pd.DataFrame()
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, num_candles)
    mt5.shutdown()
    if rates is None:
        logger.error("MT5 copy_rates returned None for %s", symbol)
        return pd.DataFrame()
    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s")
    df = df[["time", "open", "high", "low", "close", "tick_volume"]]
    return df

# fallback using requests to Binance / yfinance if needed
def fetch_binance_klines(symbol="BTCUSDT", interval="15m", limit=500):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        if isinstance(data, dict) and data.get("code"):
            return pd.DataFrame()
        df = pd.DataFrame(data, columns=[
            "open_time","open","high","low","close","volume","close_time","q","n","taker_base","taker_quote","ignore"
        ])
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
        df = df.rename(columns={"open_time":"time"})
        df[["open","high","low","close"]] = df[["open","high","low","close"]].astype(float)
        return df[["time","open","high","low","close","volume"]]
    except Exception as e:
        logger.exception("Binance fetch error: %s", e)
        return pd.DataFrame()

def fetch_candles(symbol="XAUUSD", interval="15m", limit=500):
    # Prefer MT5 (live). If fails, try binance symbols fallback.
    df = get_mt5_data(symbol, timeframe=mt5.TIMEFRAME_M15, num_candles=limit)
    if df.empty:
        # try common binance tickers
        fallbacks = ["XAUUSDT","BTCUSDT","ETHUSDT"]
        for f in fallbacks:
            df = fetch_binance_klines(f, interval=interval, limit=limit)
            if not df.empty:
                break
    return df

# ---------- indicators ----------
def compute_atr(df, period=ATR_PERIOD):
    high = df["high"]
    low = df["low"]
    close = df["close"]
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    return atr

def find_pivots_indices(df, left=LEFT_BARS, right=RIGHT_BARS):
    highs = df["high"].values
    lows = df["low"].values
    n = len(df)
    ph_indices = []
    pl_indices = []
    for i in range(left, n - right):
        window_h = highs[i-left:i+right+1]
        window_l = lows[i-left:i+right+1]
        if highs[i] == np.max(window_h):
            ph_indices.append(i)
        if lows[i] == np.min(window_l):
            pl_indices.append(i)
    return ph_indices, pl_indices

def compute_fib_levels(high, low):
    diff = high - low
    return {
        "0.0": high,
        "0.236": high - diff * 0.236,
        "0.382": high - diff * 0.382,
        "0.5": high - diff * 0.5,
        "0.618": high - diff * 0.618,
        "0.786": high - diff * 0.786,
        "1.0": low
    }

def compute_trendline_value(df, idx1, idx2, at_index, price_field="low"):
    x1, x2 = idx1, idx2
    y1 = df.iloc[idx1][price_field]
    y2 = df.iloc[idx2][price_field]
    if x2 == x1:
        return None
    m = (y2 - y1) / (x2 - x1)
    return y1 + m * (at_index - x1)

def check_rejection(df, idx, direction):
    if idx is None or idx < 1:
        return False
    row = df.iloc[idx]
    prev = df.iloc[idx-1]
    body = abs(row["close"] - row["open"])
    rng = row["high"] - row["low"]
    if rng == 0:
        return False
    body_ratio = body / rng
    if direction == "BUY":
        return (row["close"] > row["open"]) and (body_ratio > 0.25) and (row["close"] > prev["close"])
    else:
        return (row["close"] < row["open"]) and (body_ratio > 0.25) and (row["close"] < prev["close"])

def detect_trendline_break(df, pivot_indices, kind="support"):
    if len(pivot_indices) < 2:
        return False
    idx1, idx2 = pivot_indices[-2], pivot_indices[-1]
    field = "low" if kind=="support" else "high"
    y_now = compute_trendline_value(df, idx1, idx2, len(df)-1, price_field=field)
    if y_now is None:
        return False
    prev_close = df.iloc[-2]["close"]
    last_close = df.iloc[-1]["close"]
    # require significant cross (distance > 0.1% price)
    dist = abs(last_close - y_now)
    if kind=="support":
        return (prev_close <= y_now and last_close > y_now) and (dist/last_close > 0.001)
    else:
        return (prev_close >= y_now and last_close < y_now) and (dist/last_close > 0.001)

def compute_tp_sl(entry, direction, atr_val, pair):
    sl_mult = SL_MULT.get(pair, DEFAULT_SL_MULT)
    tp_mult = TP_MULT.get(pair, DEFAULT_TP_MULT)
    if atr_val is None or np.isnan(atr_val) or atr_val <= 0:
        # fallback: small percent
        pct = 0.005
        if direction=="BUY":
            sl = entry*(1-pct)
            tp = entry*(1+pct* (tp_mult/sl_mult))
        else:
            sl = entry*(1+pct)
            tp = entry*(1-pct*(tp_mult/sl_mult))
        return round(tp,5), round(sl,5)
    sl_distance = atr_val * sl_mult
    if direction=="BUY":
        sl = entry - sl_distance
        tp = entry + sl_distance * (tp_mult / sl_mult)  # ensures TP = TP_MULT * ATR
    else:
        sl = entry + sl_distance
        tp = entry - sl_distance * (tp_mult / sl_mult)
    return round(float(tp),5), round(float(sl),5)

# ---------------- core detection ----------------
def detect_signal_for_symbol(symbol="XAUUSD", interval="15m", left=LEFT_BARS, right=RIGHT_BARS):
    df = fetch_candles(symbol=symbol, interval=interval, limit=500)
    if df.empty or len(df) < MIN_CANDLES:
        logger.info("Not enough candles for %s", symbol)
        return {"pair": symbol, "signal": None, "reason": "no_data", "time": datetime.utcnow().isoformat()}

    df = df.reset_index(drop=True)
    ph_indices, pl_indices = find_pivots_indices(df, left=left, right=right)
    if not ph_indices and not pl_indices:
        logger.info("No pivots for %s", symbol)
        return {"pair": symbol, "signal": None, "reason":"no_pivots", "time": datetime.utcnow().isoformat()}

    # choose last meaningful high and low (safeguard)
    ph_idx = ph_indices[-1] if ph_indices else None
    pl_idx = pl_indices[-1] if pl_indices else None
    if ph_idx is None or pl_idx is None:
        logger.info("Missing one pivot for %s", symbol)
        return {"pair": symbol, "signal": None, "reason":"single_pivot", "time": datetime.utcnow().isoformat()}

    ph_val = df.iloc[ph_idx]["high"]
    pl_val = df.iloc[pl_idx]["low"]
    high = max(ph_val, pl_val)
    low = min(ph_val, pl_val)
    fib = compute_fib_levels(high, low)

    # Determine trend by which pivot came first
    trend = "up" if pl_idx < ph_idx else "down"
    last_close = df.iloc[-1]["close"]

    # ATR
    atr = compute_atr(df)
    latest_atr = float(atr.iloc[-1]) if not atr.isna().all() else None

    signal = None
    reason = None
    entry = float(last_close)

    # fib zone boundaries (ensure order)
    low_bound = min(fib[str(FIB_LOW)], fib[str(FIB_HIGH)])
    high_bound = max(fib[str(FIB_LOW)], fib[str(FIB_HIGH)])

    if trend=="up":
        # retracement into fib zone + bullish rejection
        if (last_close >= low_bound) and (last_close <= high_bound):
            if check_rejection(df, len(df)-1, "BUY"):
                signal = "BUY"; reason = "fibo_rejection"
    else:
        if (last_close >= low_bound) and (last_close <= high_bound):
            if check_rejection(df, len(df)-1, "SELL"):
                signal = "SELL"; reason = "fibo_rejection"

    # trendline breakout
    if signal is None:
        buy_break = detect_trendline_break(df, pl_indices, kind="support")
        sell_break = detect_trendline_break(df, ph_indices, kind="resistance")
        if buy_break:
            signal = "BUY"; reason = "trend_break"
        elif sell_break:
            signal = "SELL"; reason = "trend_break"

    if signal is None:
        logger.info("No valid setup for %s", symbol)
        return {"pair": symbol, "signal": None, "reason":"no_setup", "time": datetime.utcnow().isoformat()}

    tp, sl = compute_tp_sl(entry, signal, latest_atr, symbol)
    out = {
        "pair": symbol,
        "signal": signal,
        "entry": round(float(entry),5),
        "tp": tp,
        "sl": sl,
        "atr": latest_atr,
        "reason": reason,
        "time": datetime.utcnow().isoformat()
    }
    logger.info("Signal: %s", out)
    return out

# quick test
if __name__=="__main__":
    print(detect_signal_for_symbol("XAUUSD", interval="15m"))
