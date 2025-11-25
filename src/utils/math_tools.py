# calculate_tp_sl.py
from ..config import TP_MODE, TP_POINTS, SL_POINTS, RISK_REWARD

def calculate_tp_sl(entry: float, direction: str):
    """
    Returns (tp, sl)
    direction: 'BUY' or 'SELL'
    """
    if TP_MODE == "points":
        if direction == "BUY":
            tp = entry + float(TP_POINTS)
            sl = entry - float(SL_POINTS)
        else:
            tp = entry - float(TP_POINTS)
            sl = entry + float(SL_POINTS)
    else:  # rr mode
        if direction == "BUY":
            sl = entry - float(SL_POINTS)  # SL_POINTS used as distance for risk or user can set base
            risk = entry - sl
            tp = entry + risk * float(RISK_REWARD)
        else:
            sl = entry + float(SL_POINTS)
            risk = sl - entry
            tp = entry - risk * float(RISK_REWARD)

    return round(float(tp), 5), round(float(sl), 5)
