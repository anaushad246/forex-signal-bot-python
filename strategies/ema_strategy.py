# ema_strategy.py
# import pandas_ta as ta
import pandas_ta_classic as ta


def ema_strategy(df, fast=20, slow=50):
    """
    df: DataFrame with 'close'
    returns (signal, entry_price, extra_info)
    signal: "BUY", "SELL", or None
    """
    df = df.copy()
    df['ema_fast'] = ta.ema(df['close'], length=fast)
    df['ema_slow'] = ta.ema(df['close'], length=slow)

    if len(df) < 3:
        return None, None, {"reason": "not enough bars"}

    last = df.iloc[-1]
    prev = df.iloc[-2]

    # Golden cross on last candle
    if prev['ema_fast'] < prev['ema_slow'] and last['ema_fast'] > last['ema_slow']:
        return "BUY", float(last['close']), {"fast": fast, "slow": slow}
    # Death cross
    if prev['ema_fast'] > prev['ema_slow'] and last['ema_fast'] < last['ema_slow']:
        return "SELL", float(last['close']), {"fast": fast, "slow": slow}
    return None, None, {"reason": "no cross"}
