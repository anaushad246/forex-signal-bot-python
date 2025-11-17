import os
import logging
import requests
from datetime import datetime
from price_action_fibo import detect_signal_for_symbol


# Logger setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("backend-python.signal_generator")

# Node backend API URL (to send signal to Telegram)
NODE_API_URL = os.getenv("NODE_API_URL", "http://127.0.0.1:5000/api/v1/telegram/send")

# Mode toggle (set True to test, False for real analysis)
TEST_MODE = True  # 🔁 change to False when you want real signals

def send_signal_to_node(signal_data):
    """Send generated signal to Node backend (which will forward to Telegram)."""
    try:
        response = requests.post(NODE_API_URL, json=signal_data)
        if response.status_code == 200:
            logger.info("✅ Signal sent successfully to Node backend.")
        else:
            logger.warning(f"⚠️ Failed to send signal. Status: {response.status_code}")
    except Exception as e:
        logger.error(f"❌ Error sending signal: {e}")

def generate_signal_logic():
    """This is where real trading logic (Fibonacci, MA crossover, etc.) will go."""
    # Example mock logic: no crossover detected
    logger.info("Analyzing XAUUSD chart data...")

    # You can add your strategy here (e.g. check indicators, price levels, etc.)
    signal_detected = False  # set to True when a setup occurs

    if signal_detected:
        signal = {
            "pair": "XAUUSD",
            "signal": "BUY",
            "tp": 2400.50,
            "sl": 2388.20
        }
        return signal
    else:
        logger.info("No signal for XAUUSD: no cross")
        return None

def generate_and_send():
    """Main function to generate and send trading signals."""
    if TEST_MODE:
        # 🧪 Test Mode: Always send a dummy signal for testing
        signal = {
            "pair": "XAUUSD",
            "signal": "BUY",
            "tp": 2400.50,
            "sl": 2388.20,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        logger.info(f"📈 Test signal generated: {signal}")
        send_signal_to_node(signal)
    else:
        # 📊 Real signal generation
        signal = generate_signal_logic()
        if signal:
            send_signal_to_node(signal)
