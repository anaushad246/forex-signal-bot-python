from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # Node API
    NODE_API_BASE: str = "http://localhost:5000"
    NODE_API_SIGNALS_PATH: str = "/api/v1/signals/add"
    NODE_API_KEY: Optional[str] = None

    @property
    def NODE_API_URL(self) -> str:
        return self.NODE_API_BASE.rstrip("/") + self.NODE_API_SIGNALS_PATH

    # Data Source
    DATA_SOURCE: str = "mt5"

    # MT5 Credentials
    MT5_LOGIN: Optional[int] = None
    MT5_PASSWORD: Optional[str] = None
    MT5_SERVER: Optional[str] = None

    # Symbol/Timeframe
    SYMBOL: str = "XAUUSD"
    TIMEFRAME: str = "M15"
    PAIRS: list[str] = ["XAUUSD", "EURUSD", "GBPUSD", "USDJPY"]

    # Strategy Params
    FAST_EMA: int = 20
    SLOW_EMA: int = 50

    # TP/SL Config
    TP_MODE: str = "points"  # 'points' or 'rr'
    TP_POINTS: float = 2.0
    SL_POINTS: float = 1.0
    RISK_REWARD: float = 2.0

    # Scheduler
    SCHEDULE_MINUTES: int = 15

    # Environment
    ENV: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
