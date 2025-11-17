# app.py (UPGRADED to use multi_pair_runner)
from dotenv import load_dotenv
load_dotenv()

import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from apscheduler.schedulers.background import BackgroundScheduler
import uvicorn

# --- NEW IMPORTS ---
# We now import the main runner function and its config
from .multi_pair_runner import run_once 
from .config import SCHEDULE_MINUTES, ENV 
# --- END NEW IMPORTS ---

logging.basicConfig(level=logging.INFO if ENV == "production" else logging.DEBUG)
log = logging.getLogger(__name__)

app = FastAPI(title="Forex Signal Engine - Python")

@app.get("/")
def root():
    return {"status": "ok", "service": "forex-signal-engine"}

# --- SCHEDULER TASK (UPGRADED) ---
# This now calls the multi-pair runner
def scheduled_task():
    log.info("Scheduled run: Starting multi-pair scan...")
    try:
        # Call the main function from multi_pair_runner.py
        signals_found = run_once() 
        if signals_found:
            log.info("Scheduled run finished. %d signal(s) sent.", len(signals_found))
        else:
            log.info("Scheduled run finished. No signals found.")
    except Exception as e:
        log.error("❌ Error during scheduled multi-pair run: %s", e)

# scheduler setup to run periodically
scheduler = BackgroundScheduler()
if SCHEDULE_MINUTES and SCHEDULE_MINUTES > 0:
    scheduler.add_job(scheduled_task, 'interval', minutes=SCHEDULE_MINUTES, id='signal_job', replace_existing=True)
    scheduler.start()
    log.info("Scheduler started: running every %s minutes", SCHEDULE_MINUTES)

# --- MANUAL TRIGGER (UPGRADED) ---
@app.post("/trigger-signal")
def trigger_signal():
    try:
        signals = run_once() # Call the runner directly
        return {"message": "Signal generation manually triggered", "signals_found": len(signals)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ... (other /generate endpoints can be left or removed) ...

# helpful shutdown
@app.on_event("shutdown")
def shutdown_event():
    try:
        scheduler.shutdown(wait=False)
    except Exception:
        pass

# run via: uvicorn backend-python.app:app --reload --port 8001
if __name__ == "__main__":
    # Note: This direct run won't work due to relative imports.
    # Always run using the uvicorn command from the root folder.
    log.warning("This file is not meant to be run directly. Use: uvicorn backend-python.app:app --reload --port 8001")