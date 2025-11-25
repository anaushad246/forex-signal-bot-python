import time
from typing import List, Dict, Any

from ..config import settings
from ..utils.logger import logger
from ..utils.notification import post_signal
from ..data.interface import DataProvider
from ..data.mt5 import MT5Provider
from ..data.binance import BinanceProvider
from ..strategies.fibo import FiboStrategy, FiboConfig
from ..core.risk import RiskConfig

class Engine:
    def __init__(self):
        self.provider: DataProvider = self._get_provider()
        
        # Initialize strategy with config
        risk_cfg = RiskConfig(
            atr_period=14, # Could come from settings
            tp_ratios={p: settings.RISK_REWARD for p in settings.PAIRS}
        )
        fibo_cfg = FiboConfig(
            risk_config=risk_cfg,
            ema_period=200, # Could come from settings
            use_session_filter=True
        )
        self.strategy = FiboStrategy(fibo_cfg)
        
    def _get_provider(self) -> DataProvider:
        if settings.DATA_SOURCE == "mt5":
            return MT5Provider()
        else:
            return BinanceProvider()

    def run_once(self) -> List[Dict[str, Any]]:
        signals = []
        logger.info(f"Starting analysis for pairs: {settings.PAIRS}")
        
        for symbol in settings.PAIRS:
            try:
                # Fetch data
                df = self.provider.get_candles(symbol, settings.TIMEFRAME, limit=600)
                
                if df.empty:
                    logger.warning(f"No data for {symbol}")
                    continue
                    
                # Detect signal
                result = self.strategy.detect_signal(df, symbol)
                
                if result and result.get("signal"):
                    logger.info(f"Signal detected for {symbol}: {result['signal']}")
                    signals.append(result)
                    
                    # Post to Node
                    payload = {
                        "pair": result.get("pair"),
                        "type": result.get("signal"),
                        "entry": result.get("entry"),
                        "sl": result.get("sl"),
                        "tp": result.get("tp"),
                        "strategy": "fibo_trend",
                        "reason": result.get("reason"),
                        "atr": result.get("atr"),
                        "timeframe": settings.TIMEFRAME
                    }
                    post_signal(payload)
                else:
                    logger.debug(f"No signal for {symbol}: {result.get('reason')}")
                    
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}", exc_info=True)
                
        if not signals:
            logger.info("No signals found this run.")
            
        return signals

    def shutdown(self):
        if isinstance(self.provider, MT5Provider):
            self.provider.shutdown()

# Create a global instance or function to run
def run_once():
    engine = Engine()
    try:
        return engine.run_once()
    finally:
        engine.shutdown()