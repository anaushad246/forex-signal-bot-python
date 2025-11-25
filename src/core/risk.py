from dataclasses import dataclass, field
from typing import Dict, Tuple, Optional
import numpy as np
import pandas as pd

@dataclass
class RiskConfig:
    # ATR / SLTP with volatility regimes
    atr_period: int = 14
    atr_volatility_lookback: int = 50
    
    # SL multipliers by pair and volatility regime
    sl_mults: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "XAUUSD": {"low_vol": 1.2, "normal": 1.5, "high_vol": 2.0},
        "EURUSD": {"low_vol": 1.3, "normal": 1.8, "high_vol": 2.5},
        "GBPUSD": {"low_vol": 1.5, "normal": 2.0, "high_vol": 2.8},
        "USDJPY": {"low_vol": 1.2, "normal": 1.6, "high_vol": 2.2}
    })
    
    # TP multipliers (as ratio to SL)
    tp_ratios: Dict[str, float] = field(default_factory=lambda: {
        "XAUUSD": 2.0,
        "EURUSD": 2.0,
        "GBPUSD": 2.0,
        "USDJPY": 2.0
    })
    
    # Decimal precision per pair
    decimal_places: Dict[str, int] = field(default_factory=lambda: {
        "XAUUSD": 2,
        "EURUSD": 5,
        "GBPUSD": 5,
        "USDJPY": 3,
        "BTCUSDT": 2,
        "ETHUSDT": 2
    })
    default_decimals: int = 5
    
    # Minimum SL distance
    min_sl_distance: Dict[str, float] = field(default_factory=lambda: {
        "XAUUSD": 3.0,
        "EURUSD": 0.0015,
        "GBPUSD": 0.0020,
        "USDJPY": 0.20
    })
    default_min_sl_pct: float = 0.002
    
    # Maximum SL distance
    max_sl_distance: Dict[str, float] = field(default_factory=lambda: {
        "XAUUSD": 25.0,
        "EURUSD": 0.0080,
        "GBPUSD": 0.0100,
        "USDJPY": 1.50
    })
    default_max_sl_pct: float = 0.03
    
    # Volatility thresholds
    vol_low_percentile: float = 33.3
    vol_high_percentile: float = 66.7

class RiskManager:
    def __init__(self, config: RiskConfig = RiskConfig()):
        self.cfg = config
    
    def detect_volatility_regime(self, atr_series: pd.Series, lookback: int = 50) -> str:
        if len(atr_series) < lookback:
            return "normal"
        
        recent_atr = atr_series.iloc[-lookback:]
        current_atr = atr_series.iloc[-1]
        
        low_threshold = np.percentile(recent_atr, self.cfg.vol_low_percentile)
        high_threshold = np.percentile(recent_atr, self.cfg.vol_high_percentile)
        
        if current_atr <= low_threshold:
            return "low_vol"
        elif current_atr >= high_threshold:
            return "high_vol"
        else:
            return "normal"
    
    def get_sl_multiplier(self, pair: str, vol_regime: str) -> float:
        if pair in self.cfg.sl_mults:
            return self.cfg.sl_mults[pair].get(vol_regime, self.cfg.sl_mults[pair]["normal"])
        return 1.5 if vol_regime == "normal" else (1.2 if vol_regime == "low_vol" else 2.0)
    
    def get_tp_ratio(self, pair: str) -> float:
        return self.cfg.tp_ratios.get(pair, 2.0)
    
    def get_decimal_places(self, pair: str) -> int:
        return self.cfg.decimal_places.get(pair, self.cfg.default_decimals)
    
    def get_min_sl_distance(self, pair: str, entry: float) -> float:
        if pair in self.cfg.min_sl_distance:
            return self.cfg.min_sl_distance[pair]
        return entry * self.cfg.default_min_sl_pct
    
    def get_max_sl_distance(self, pair: str, entry: float) -> float:
        if pair in self.cfg.max_sl_distance:
            return self.cfg.max_sl_distance[pair]
        return entry * self.cfg.default_max_sl_pct
    
    def compute_tp_sl(
        self, 
        entry: float, 
        direction: str, 
        atr_val: float, 
        pair: str,
        atr_series: pd.Series
    ) -> Tuple[float, float, str]:
        vol_regime = self.detect_volatility_regime(atr_series, self.cfg.atr_volatility_lookback)
        
        sl_mult = self.get_sl_multiplier(pair, vol_regime)
        tp_ratio = self.get_tp_ratio(pair)
        decimals = self.get_decimal_places(pair)
        min_sl = self.get_min_sl_distance(pair, entry)
        max_sl = self.get_max_sl_distance(pair, entry)
        
        if atr_val is None or np.isnan(atr_val) or atr_val <= 0:
            if "JPY" in pair:
                sl_distance = entry * 0.008
            elif "XAU" in pair:
                sl_distance = entry * 0.01
            else:
                sl_distance = entry * 0.005
        else:
            sl_distance = atr_val * sl_mult
        
        sl_distance = max(min_sl, min(sl_distance, max_sl))
        
        if direction == "BUY":
            sl = entry - sl_distance
            tp = entry + (sl_distance * tp_ratio)
        else:
            sl = entry + sl_distance
            tp = entry - (sl_distance * tp_ratio)
        
        tp = round(float(tp), decimals)
        sl = round(float(sl), decimals)
        
        return tp, sl, vol_regime
