import requests
import json
from ..config import settings
from ..utils.logger import logger

def post_signal(payload: dict, timeout=10, retries=3):
    """
    Sends signal to Node.js backend.
    """
    headers = {"Content-Type": "application/json"}
    if settings.NODE_API_KEY:
        headers["Authorization"] = f"Bearer {settings.NODE_API_KEY}"

    url = settings.NODE_API_URL
    
    for attempt in range(1, retries + 1):
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=timeout)
            if r.status_code < 300:
                logger.info(f"Successfully posted signal to Node: {r.text}")
                return r.json()
            else:
                logger.warning(f"Node returned status {r.status_code}: {r.text}")
        except Exception as e:
            logger.error(f"Error posting to Node (attempt {attempt}): {e}")
            
    # Don't raise, just log error so we don't crash the loop
    logger.error("Failed to post signal to Node after retries")
    return None
