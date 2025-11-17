# mt5_wrapper.py
import MetaTrader5 as mt5
import pandas as pd
from ..config import MT5_LOGIN, MT5_PASSWORD, MT5_SERVER
import logging

log = logging.getLogger(__name__)

# expose timeframe constants for mapping
TIMEFRAME_M1 = mt5.TIMEFRAME_M1
TIMEFRAME_M5 = mt5.TIMEFRAME_M5
TIMEFRAME_M15 = mt5.TIMEFRAME_M15
TIMEFRAME_H1 = mt5.TIMEFRAME_H1
TIMEFRAME_H4 = mt5.TIMEFRAME_H4
TIMEFRAME_D1 = mt5.TIMEFRAME_D1

_initialized = False

def init_mt5():
    global _initialized
    if _initialized:
        return True
    # If credentials provided, use them, else try to init default terminal
    if MT5_LOGIN and MT5_PASSWORD and MT5_SERVER:
        ok = mt5.initialize(login=int(MT5_LOGIN), password=MT5_PASSWORD, server=MT5_SERVER)
    else:
        ok = mt5.initialize()
    if not ok:
        raise RuntimeError("MT5 initialize failed: " + str(mt5.last_error()))
    _initialized = True
    return True

def get_rates(symbol, timeframe, bars=200):
    if not _initialized:
        init_mt5()
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
    if rates is None or len(rates) == 0:
        raise RuntimeError(f"No rates from MT5 for {symbol}")
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    # rename columns if needed
    return df[['time', 'open', 'high', 'low', 'close', 'tick_volume']].rename(columns={'tick_volume': 'volume'})
