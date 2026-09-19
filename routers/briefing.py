from fastapi import APIRouter, HTTPException, status
from typing import Optional
import threading
import daily_briefing

router = APIRouter()

_scheduler_started = False
_scheduler_thread: Optional[threading.Thread] = None


@router.get("/content", response_model=dict)
def get_briefing_content():
    try:
        briefing = daily_briefing.assemble_briefing()
        return {"status": "success", "briefing": briefing}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to assemble briefing: {str(e)}")


@router.post("/send", response_model=dict)
def send_briefing_now():
    try:
        briefing = daily_briefing.send_briefing()
        return {"status": "success", "message": "Briefing sent successfully", "briefing": briefing}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send briefing: {str(e)}")


@router.post("/scheduler/start", response_model=dict)
def start_scheduler_endpoint():
    global _scheduler_started, _scheduler_thread
    if _scheduler_started:
        return {"status": "already_running", "message": "Scheduler is already running."}
    try:
        daily_briefing.start_scheduler()
        _scheduler_started = True
        _scheduler_thread = threading.current_thread()
        return {"status": "success", "message": "Daily briefing scheduler started. Will run at 7:00 AM."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start scheduler: {str(e)}")


@router.get("/scheduler/status", response_model=dict)
def get_scheduler_status():
    return {"status": "running" if _scheduler_started else "stopped", "started": _scheduler_started}