import os
from dotenv import load_dotenv
load_dotenv()

# Node API
NODE_API_BASE = os.getenv("NODE_API_BASE", "http://localhost:5000")
NODE_API_SIGNALS_PATH = os.getenv("NODE_API_SIGNALS_PATH", "/api/v1/signals/add")
NODE_API_URL = NODE_API_BASE.rstrip("/") + NODE_API_SIGNALS_PATH

NODE_API_KEY = os.getenv("NODE_API_KEY")  # optional

# Data source
DATA_SOURCE = os.getenv("DATA_SOURCE", "mt5").lower()

# MT5 creds
MT5_LOGIN = os.getenv("MT5_LOGIN")
MT5_PASSWORD = os.getenv("MT5_PASSWORD")
MT5_SERVER = os.getenv("MT5_SERVER")

# Symbol/timeframe
SYMBOL = os.getenv("SYMBOL", "XAUUSD")
TIMEFRAME = os.getenv("TIMEFRAME", "M15")

# Strategy params
FAST_EMA = int(os.getenv("FAST_EMA", 20))
SLOW_EMA = int(os.getenv("SLOW_EMA", 50))

# TP/SL config
TP_MODE = os.getenv("TP_MODE", "points")  # 'points' or 'rr'
TP_POINTS = float(os.getenv("TP_POINTS", 2.0))
SL_POINTS = float(os.getenv("SL_POINTS", 1.0))
RISK_REWARD = float(os.getenv("RISK_REWARD", 2.0))

# Scheduler
SCHEDULE_MINUTES = int(os.getenv("SCHEDULE_MINUTES", 15))

ENV = os.getenv("ENV", "development")
