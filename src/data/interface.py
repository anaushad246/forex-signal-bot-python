from abc import ABC, abstractmethod
import pandas as pd

class DataProvider(ABC):
    @abstractmethod
    def get_candles(self, symbol: str, timeframe: str, limit: int = 500) -> pd.DataFrame:
        """
        Fetch candles for a given symbol and timeframe.
        Returns a DataFrame with columns: time, open, high, low, close, volume.
        """
        pass
