import requests
import pandas as pd
from .interface import DataProvider
from ..utils.logger import logger

class BinanceProvider(DataProvider):
    def get_candles(self, symbol: str, timeframe: str, limit: int = 500) -> pd.DataFrame:
        # Map common forex symbols to Binance USDT pairs if needed
        fallback_map = {
            "XAUUSD": "XAUUSDT", 
            "EURUSD": "EURUSDT", 
            "GBPUSD": "GBPUSDT", 
            "USDJPY": "USDJPY"
        }
        binance_symbol = fallback_map.get(symbol, symbol)
        
        # Map timeframe to Binance format (usually same but just in case)
        # Binance supports: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
        
        url = f"https://api.binance.com/api/v3/klines?symbol={binance_symbol}&interval={timeframe.lower()}&limit={limit}"
        
        try:
            r = requests.get(url, timeout=10)
            data = r.json()
            
            if isinstance(data, dict) and data.get("code"):
                logger.debug(f"Binance API returned error for {binance_symbol}: {data}")
                return pd.DataFrame()
                
            df = pd.DataFrame(data, columns=[
                "open_time", "open", "high", "low", "close", "volume",
                "close_time", "q", "n", "taker_base", "taker_quote", "ignore"
            ])
            
            df["time"] = pd.to_datetime(df["open_time"], unit="ms")
            for c in ("open", "high", "low", "close", "volume"):
                df[c] = df[c].astype(float)
                
            return df[["time", "open", "high", "low", "close", "volume"]]
            
        except Exception as e:
            logger.error(f"Binance fetch error for {binance_symbol}: {e}", exc_info=True)
            return pd.DataFrame()
