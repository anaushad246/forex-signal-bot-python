from fastapi import FastAPI, HTTPException
from apscheduler.schedulers.background import BackgroundScheduler
import uvicorn

from .config import settings
from .utils.logger import logger
from .core.engine import run_once

app = FastAPI(title="Forex Signal Engine - Python")

@app.get("/")
def root():
    return {"status": "ok", "service": "forex-signal-engine"}

def scheduled_task():
    logger.info("Scheduled run: Starting multi-pair scan...")
    try:
        signals_found = run_once()
        if signals_found:
            logger.info(f"Scheduled run finished. {len(signals_found)} signal(s) sent.")
        else:
            logger.info("Scheduled run finished. No signals found.")
    except Exception as e:
        logger.error(f"Error during scheduled multi-pair run: {e}", exc_info=True)

# Scheduler setup
scheduler = BackgroundScheduler()
if settings.SCHEDULE_MINUTES > 0:
    scheduler.add_job(
        scheduled_task, 
        'interval', 
        minutes=settings.SCHEDULE_MINUTES, 
        id='signal_job', 
        replace_existing=True
    )
    scheduler.start()
    logger.info(f"Scheduler started: running every {settings.SCHEDULE_MINUTES} minutes")

@app.post("/trigger-signal")
def trigger_signal():
    try:
        signals = run_once()
        return {"message": "Signal generation manually triggered", "signals_found": len(signals)}
    except Exception as e:
        logger.error(f"Error triggering signal: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.on_event("shutdown")
def shutdown_event():
    try:
        scheduler.shutdown(wait=False)
    except Exception:
        pass

if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8001, reload=True)