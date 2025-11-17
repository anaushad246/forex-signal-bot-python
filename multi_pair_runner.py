# multi_pair_runner.py (Upgraded)
import os, logging, time
from .price_action_fibo import detect_signal_for_symbol
import requests

logger = logging.getLogger("multi_pair_runner")
logger.setLevel(logging.INFO)

# list of pairs to check
PAIRS = ["XAUUSD","EURUSD","GBPUSD","USDJPY"]
INTERVAL = "15m"

# --- FIXED: Points to the correct Node.js endpoint ---
NODE_API_URL = os.getenv("NODE_API_URL", "http://127.0.0.1:5000/api/v1/signals/add")

def send_to_node(signal_payload):
    try:
        res = requests.post(NODE_API_URL, json=signal_payload, timeout=10)
        logger.info("POST %s -> %s", NODE_API_URL, res.status_code)
        
        # Check for 201 (Created) from the addSignal controller
        return res.status_code == 201 
        
    except Exception as e:
        logger.exception("Send to node failed: %s", e)
        return False

def run_once():
    signals = []
    for p in PAIRS:
        try:
            s = detect_signal_for_symbol(p, interval=INTERVAL)
            if s and s.get("signal"):
                signals.append(s)
        except Exception as e:
            logger.exception("Error checking %s: %s", p, e)
    if not signals:
        logger.info("No signals found for any pair.")
        return signals
    
    # send each signal to node
    for sig in signals:
        
       # --- UPGRADED: Payload now includes all new fields ---
        payload = {
            "pair": sig.get("pair"),
            "type": sig.get("signal"), # "BUY" or "SELL"
            "entry": sig.get("entry"),
            "sl": sig.get("sl"),
            "tp": sig.get("tp"),
            
            # New Analytics Fields
            "strategy": "fibo_trend", # Hardcoded for now
            "reason": sig.get("reason"),
            "atr": sig.get("atr"),
            "timeframe": INTERVAL
        }
        # --- END UPGRADE ---
        
        ok = send_to_node(payload)
        if ok:
            logger.info("Signal saved and sent for %s", sig["pair"])
        else:
            logger.warning("Failed to send for %s", sig["pair"])
    return signals

if __name__=="__main__":
    run_once()