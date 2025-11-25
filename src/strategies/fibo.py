import logging
from dataclasses import dataclass, field
from datetime import datetime, time as dtime
from typing import Dict, Any, Optional

import pandas as pd
import numpy as np

from ..core.risk import RiskManager, RiskConfig
from .patterns import Indicators, PatternDetector

logger = logging.getLogger(__name__)

@dataclass
class FiboConfig:
    # Geometry
    left_bars: int = 10
    right_bars: int = 5

    # Trend & RSI
    ema_period: int = 200
    ema_buffer_atr_frac: float = 0.2
    rsi_period: int = 14
    rsi_overbought: int = 70
    rsi_oversold: int = 30
    
    # Session
    use_session_filter: bool = False
    session_start_utc: dtime = dtime(8, 0)
    session_end_utc: dtime = dtime(21, 0)

    # Fibonacci
    fib_low: float = 0.382
    fib_high: float = 0.618
    
    # Risk Config
    risk_config: RiskConfig = field(default_factory=RiskConfig)

class FiboStrategy:
    def __init__(self, config: FiboConfig = FiboConfig()):
        self.cfg = config
        self.risk_manager = RiskManager(config.risk_config)

    def is_active_session(self) -> bool:
        if not self.cfg.use_session_filter:
            return True
        now = datetime.utcnow().time()
        return self.cfg.session_start_utc <= now <= self.cfg.session_end_utc

    def detect_signal(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        if df.empty:
            return {"pair": symbol, "signal": None, "reason": "no_data"}

        # Precompute indicators
        atr_series = Indicators.atr(df, self.cfg.risk_config.atr_period)
        ema_series = Indicators.ema(df, self.cfg.ema_period)
        rsi_series = Indicators.rsi_wilder(df, self.cfg.rsi_period)

        latest_atr = float(atr_series.iloc[-1])
        latest_close = float(df.iloc[-1]["close"])
        latest_ema = float(ema_series.iloc[-1])
        latest_rsi = float(rsi_series.iloc[-1])

        # Session filter
        if not self.is_active_session():
            return {"pair": symbol, "signal": None, "reason": "session_closed"}

        # Trend filter with buffer
        ema_buffer = (latest_atr * self.cfg.ema_buffer_atr_frac) if latest_atr > 0 else 0
        if latest_close > (latest_ema + ema_buffer):
            trend = "UP"
        elif latest_close < (latest_ema - ema_buffer):
            trend = "DOWN"
        else:
            trend = "NEUTRAL"

        if trend == "NEUTRAL":
            return {"pair": symbol, "signal": None, "reason": "trend_neutral", "time": datetime.utcnow().isoformat()}

        # Pivots (vectorized)
        ph_indices, pl_indices = PatternDetector.find_pivots_vectorized(df, self.cfg.left_bars, self.cfg.right_bars)
        if not ph_indices or not pl_indices:
            return {"pair": symbol, "signal": None, "reason": "no_pivots", "time": datetime.utcnow().isoformat()}

        ph_idx = ph_indices[-1] if ph_indices else None
        pl_idx = pl_indices[-1] if pl_indices else None
        
        # We need at least one pivot of each type to define a range? 
        # Original code logic:
        # ph_val = float(df.iloc[ph_idx]["high"])
        # pl_val = float(df.iloc[pl_idx]["low"])
        # high = max(ph_val, pl_val) ... wait, this logic in original code was a bit weird if it just took the last of each.
        # But I will preserve original logic for now.
        
        if ph_idx is None or pl_idx is None:
             return {"pair": symbol, "signal": None, "reason": "single_pivot", "time": datetime.utcnow().isoformat()}

        ph_val = float(df.iloc[ph_idx]["high"])
        pl_val = float(df.iloc[pl_idx]["low"])
        
        # Original logic:
        high = max(ph_val, pl_val)
        low = min(ph_val, pl_val)
        
        fib = PatternDetector.compute_fib_levels(high, low, self.cfg.fib_low, self.cfg.fib_high)
        fib_low_val = min(fib["0.382"], fib["0.618"])
        fib_high_val = max(fib["0.382"], fib["0.618"])

        signal = None
        reason = None

        # BUY path
        if trend == "UP":
            in_zone = (latest_close >= fib_low_val) and (latest_close <= fib_high_val)
            if in_zone and PatternDetector.check_rejection(df, len(df) - 1, "BUY"):
                if latest_rsi < self.cfg.rsi_overbought:
                    signal = "BUY"
                    reason = "fibo_rejection_uptrend"
            if signal is None and PatternDetector.detect_trendline_break(df, ph_indices, kind="resistance"):
                if latest_rsi < self.cfg.rsi_overbought:
                    signal = "BUY"
                    reason = "trendline_break_uptrend"

        # SELL path
        elif trend == "DOWN":
            in_zone = (latest_close >= fib_low_val) and (latest_close <= fib_high_val)
            if in_zone and PatternDetector.check_rejection(df, len(df) - 1, "SELL"):
                if latest_rsi > self.cfg.rsi_oversold:
                    signal = "SELL"
                    reason = "fibo_rejection_downtrend"
            if signal is None and PatternDetector.detect_trendline_break(df, pl_indices, kind="support"):
                if latest_rsi > self.cfg.rsi_oversold:
                    signal = "SELL"
                    reason = "trendline_break_downtrend"

        if signal is None:
            return {"pair": symbol, "signal": None, "reason": "no_setup", "time": datetime.utcnow().isoformat()}

        # Enhanced TP/SL calculation
        entry = latest_close
        tp, sl, vol_regime = self.risk_manager.compute_tp_sl(entry, signal, latest_atr, symbol, atr_series)
        
        # Calculate risk-reward ratio
        if signal == "BUY":
            risk = entry - sl
            reward = tp - entry
        else:
            risk = sl - entry
            reward = entry - tp
        
        rr_ratio = reward / risk if risk > 0 else 0

        out = {
            "pair": symbol,
            "signal": signal,
            "entry": round(entry, self.risk_manager.get_decimal_places(symbol)),
            "tp": tp,
            "sl": sl,
            "atr": round(latest_atr, 6) if latest_atr else 0,
            "vol_regime": vol_regime,
            "rr_ratio": round(rr_ratio, 2),
            "risk_pips": round(abs(risk), 5),
            "reward_pips": round(abs(reward), 5),
            "reason": f"{reason} | EMA200={round(latest_ema, 5)} | RSI={round(latest_rsi, 2)} | Vol={vol_regime}",
            "time": datetime.utcnow().isoformat()
        }
        logger.info(f"Signal found for {symbol}: {signal}")
        return out