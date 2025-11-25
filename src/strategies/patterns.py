import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Optional

class Indicators:
    """Pure pandas/numpy-based indicators optimized for vectorized ops."""

    @staticmethod
    def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
        high = df["high"]
        low = df["low"]
        close = df["close"]
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period, min_periods=1).mean()
        return atr

    @staticmethod
    def ema(df: pd.DataFrame, period: int = 200) -> pd.Series:
        return df["close"].ewm(span=period, adjust=False).mean()

    @staticmethod
    def rsi_wilder(df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Wilder's smoothing (RMA) implementation via ewm with alpha=1/period."""
        delta = df["close"].diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
        rs = avg_gain / (avg_loss.replace(0, np.nan))
        rsi = 100 - (100 / (1 + rs))
        rsi = rsi.fillna(50)
        return rsi

class PatternDetector:
    """Pivots, fibs, trendline utilities. Designed for vectorized pivot detection."""

    @staticmethod
    def find_pivots_vectorized(df: pd.DataFrame, left: int, right: int) -> Tuple[List[int], List[int]]:
        """Vectorized pivot detection using rolling max/min with center window."""
        window = left + right + 1
        high_roll_max = df["high"].rolling(window=window, center=True).max()
        low_roll_min = df["low"].rolling(window=window, center=True).min()
        ph_mask = (df["high"] == high_roll_max)
        pl_mask = (df["low"] == low_roll_min)
        ph_indices = df.index[ph_mask.fillna(False)].tolist()
        pl_indices = df.index[pl_mask.fillna(False)].tolist()
        return ph_indices, pl_indices

    @staticmethod
    def compute_fib_levels(high: float, low: float, fib_low: float = 0.382, fib_high: float = 0.618) -> Dict[str, float]:
        diff = high - low
        return {
            "0.0": high,
            "0.382": high - diff * fib_low,
            "0.618": high - diff * fib_high,
            "1.0": low,
        }

    @staticmethod
    def trendline_value_between(df: pd.DataFrame, idx1: int, idx2: int, at_index: int, price_field: str = "low") -> Optional[float]:
        if idx1 == idx2:
            return None
        x1, x2 = float(idx1), float(idx2)
        y1 = float(df.iloc[idx1][price_field])
        y2 = float(df.iloc[idx2][price_field])
        m = (y2 - y1) / (x2 - x1)
        return y1 + m * (at_index - x1)

    @staticmethod
    def detect_trendline_break(df: pd.DataFrame, pivot_indices: List[int], kind: str = "support") -> bool:
        """Clean trendline-break detection with tolerance."""
        if len(pivot_indices) < 2:
            return False
        idx1, idx2 = pivot_indices[-2], pivot_indices[-1]
        price_field = "low" if kind == "support" else "high"
        y_now = PatternDetector.trendline_value_between(df, idx1, idx2, len(df) - 1, price_field=price_field)
        if y_now is None:
            return False
        prev_close = float(df.iloc[-2]["close"])
        last_close = float(df.iloc[-1]["close"])
        tol = 0.0005 * last_close
        if kind == "support":
            return (prev_close >= (y_now - tol)) and (last_close < (y_now - tol))
        else:
            return (prev_close <= (y_now + tol)) and (last_close > (y_now + tol))

    @staticmethod
    def check_rejection(df: pd.DataFrame, idx: int, direction: str) -> bool:
        """Rejection candle logic: body at least 30% of range."""
        if idx is None or idx < 1 or idx >= len(df):
            return False
        row = df.iloc[idx]
        prev = df.iloc[idx - 1]
        body = abs(row["close"] - row["open"])
        rng = row["high"] - row["low"]
        if rng == 0 or np.isnan(rng):
            return False
        body_ratio = body / rng
        if body_ratio < 0.3:
            return False
        if direction == "BUY":
            return (row["close"] > row["open"]) and (row["close"] > prev["close"])
        else:
            return (row["close"] < row["open"]) and (row["close"] < prev["close"])
