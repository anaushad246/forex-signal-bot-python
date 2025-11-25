import MetaTrader5 as mt5
import pandas as pd
from typing import Optional
from .interface import DataProvider
from ..config import settings
from ..utils.logger import logger

class MT5Provider(DataProvider):
    def __init__(self):
        self._initialized = False

    def _initialize(self):
        if self._initialized:
            return
        
        if settings.MT5_LOGIN and settings.MT5_PASSWORD and settings.MT5_SERVER:
            ok = mt5.initialize(
                login=int(settings.MT5_LOGIN),
                password=settings.MT5_PASSWORD,
                server=settings.MT5_SERVER
            )
        else:
            ok = mt5.initialize()
            
        if not ok:
            error = mt5.last_error()
            logger.error(f"MT5 initialize failed: {error}")
            raise RuntimeError(f"MT5 initialize failed: {error}")
            
        self._initialized = True
        logger.info("MT5 initialized successfully")

    def _map_timeframe(self, tf_str: str):
        mapping = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        return mapping.get(tf_str.upper(), mt5.TIMEFRAME_M15)

    def get_candles(self, symbol: str, timeframe: str, limit: int = 500) -> pd.DataFrame:
        try:
            self._initialize()
            
            mt5_tf = self._map_timeframe(timeframe)
            rates = mt5.copy_rates_from_pos(symbol, mt5_tf, 0, limit)
            
            if rates is None or len(rates) == 0:
                logger.warning(f"No rates from MT5 for {symbol}")
                return pd.DataFrame()
                
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            
            # Ensure columns are correct
            df = df[['time', 'open', 'high', 'low', 'close', 'tick_volume']]
            df = df.rename(columns={'tick_volume': 'volume'})
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching MT5 data for {symbol}: {e}", exc_info=True)
            return pd.DataFrame()

    def shutdown(self):
        mt5.shutdown()
        self._initialized = False
