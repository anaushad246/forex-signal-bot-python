from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # --- Server Config (NEW) ---
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    
    # --- Existing Config ---
    # Node API
    NODE_API_BASE: str = "http://localhost:5000"
    NODE_API_SIGNALS_PATH: str = "/api/v1/signals/add"
    NODE_API_KEY: Optional[str] = None

    @property
    def NODE_API_URL(self) -> str:
        return self.NODE_API_BASE.rstrip("/") + self.NODE_API_SIGNALS_PATH

    # Data Source & MT5
    DATA_SOURCE: str = "mt5"
    MT5_LOGIN: Optional[int] = None
    MT5_PASSWORD: Optional[str] = None
    MT5_SERVER: Optional[str] = None

    # Trading Params
    SYMBOL: str = "XAUUSD"
    TIMEFRAME: str = "M15"
    PAIRS: list[str] = ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY"]
    
    # Strategy & Risk
    FAST_EMA: int = 20
    SLOW_EMA: int = 50
    TP_MODE: str = "points"
    TP_POINTS: float = 2.0
    SL_POINTS: float = 1.0
    RISK_REWARD: float = 2.0

    # Scheduler
    SCHEDULE_MINUTES: int = 15
    ENV: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()