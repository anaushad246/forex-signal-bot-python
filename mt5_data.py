import MetaTrader5 as mt5
import pandas as pd

def get_mt5_data(symbol="XAUUSD", timeframe=mt5.TIMEFRAME_M15, num_candles=200):
    if not mt5.initialize():
        print("❌ MetaTrader connection failed:", mt5.last_error())
        return None

    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, num_candles)
    mt5.shutdown()

    if rates is None:
        print("⚠️ Failed to get data:", mt5.last_error())
        return None

    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    return df
