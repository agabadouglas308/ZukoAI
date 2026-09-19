from fastapi import APIRouter, Query
from typing import List, Dict, Any
from health_monitor import monitor

router = APIRouter()


@router.get("", response_model=List[Dict[str, Any]])
def get_health_snapshot():
    return monitor.get_snapshot()


@router.get("/history", response_model=List[Dict[str, Any]])
def get_health_history(limit: int = Query(20, ge=1, le=100)):
    history = monitor.get_history(limit)
    return [
        {"name": row[0], "status": row[1], "latency_ms": row[2],
         "message": row[3], "first_failed_at": row[4], "last_checked": row[5]}
        for row in history
    ]