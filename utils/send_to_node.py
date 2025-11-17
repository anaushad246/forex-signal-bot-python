# send_to_node.py
import requests
import logging
import json
from ..config import NODE_API_URL, NODE_API_KEY

log = logging.getLogger(__name__)

HEADERS = {"Content-Type": "application/json"}
if NODE_API_KEY:
    HEADERS["Authorization"] = f"Bearer {NODE_API_KEY}"

def post_signal(payload: dict, timeout=10, retries=3):
    """
    payload example:
    {
      "pair": "XAUUSD",
      "type": "BUY",
      "entry": 2412.5,
      "sl": 2405.0,
      "tp": 2425.0
    }
    """
    for attempt in range(1, retries + 1):
        try:
            r = requests.post(NODE_API_URL, json=payload, headers=HEADERS, timeout=timeout)
            if r.status_code < 300:
                log.info("Successfully posted signal to Node: %s", r.text)
                return r.json()
            else:
                log.warning("Node returned status %s: %s", r.status_code, r.text)
        except Exception as e:
            log.exception("Error posting to Node (attempt %s): %s", attempt, e)
    raise RuntimeError("Failed to post signal to Node after retries")
