# fetch_data.py
import logging
import pandas as pd
from . import mt5_wrapper
import yfinance as yf
from ..config import DATA_SOURCE, SYMBOL, TIMEFRAME

log = logging.getLogger(__name__)

def timeframe_to_mt5(tf_str):
    # Map common string timeframe to mt5 constant inside mt5_wrapper
    mapping = {
        "M1": mt5_wrapper.TIMEFRAME_M1,
        "M5": mt5_wrapper.TIMEFRAME_M5,
        "M15": mt5_wrapper.TIMEFRAME_M15,
        "H1": mt5_wrapper.TIMEFRAME_H1,
        "H4": mt5_wrapper.TIMEFRAME_H4,
        "D1": mt5_wrapper.TIMEFRAME_D1,
    }
    return mapping.get(tf_str.upper(), mt5_wrapper.TIMEFRAME_M15)

def get_ohlcv(symbol: str = SYMBOL, timeframe: str = TIMEFRAME, bars: int = 200) -> pd.DataFrame:
    """
    Returns DataFrame with columns: time, open, high, low, close, volume
    """
    if DATA_SOURCE == "mt5":
        try:
            tf = timeframe_to_mt5(timeframe)
            df = mt5_wrapper.get_rates(symbol, tf, bars)
            return df
        except Exception as e:
            log.warning("MT5 fetch failed, falling back to yfinance: %s", e)

    # Fallback via yfinance (best-effort)
    # For XAUUSD, yfinance ticker for COMEX gold futures is 'GC=F' but spot XAUUSD may be 'XAUUSD=X' or not available
    # We'll try some common tickers for XAUUSD; user may change symbol to supported one.
    yf_symbol = symbol
    # simple mapping for convenience
    if symbol.upper() in ("XAUUSD", "XAU/USD", "XAU"):
        yf_symbol = "GC=F"  # gold futures as fallback
    data = yf.download(yf_symbol, period="5d", interval="15m", progress=False) if timeframe.upper().startswith("M") else yf.download(yf_symbol, period="60d", interval="1h", progress=False)
    if data.empty:
        raise RuntimeError("No data from fallback yfinance for symbol " + yf_symbol)
    data = data.reset_index().rename(columns={"Datetime": "time", "index": "time", "Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
    # keep last `bars` rows
    df = data.tail(bars).copy()
    df['time'] = pd.to_datetime(df['Date'] if 'Date' in df.columns else df['Datetime'] if 'Datetime' in df.columns else df.index)
    df = df[['time', 'Open', 'High', 'Low', 'Close', 'Volume']].rename(columns={'Open':'open','High':'high','Low':'low','Close':'close','Volume':'volume'})
    df = df.reset_index(drop=True)
    return df
