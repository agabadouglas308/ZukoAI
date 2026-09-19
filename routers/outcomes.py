from fastapi import APIRouter, Query
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
import outcome_tracker

router = APIRouter()


class DisableRequest(BaseModel):
    feature: str
    reason: str = "manual"


@router.get("/stats", response_model=Dict[str, Any])
def stats(timeframe: str = Query("all", pattern="^(1h|24h|7d|30d|all)$")):
    return outcome_tracker.get_stats(timeframe)


@router.get("/scoreboard", response_model=List[Dict[str, Any]])
def scoreboard(timeframe: str = Query("all", pattern="^(1h|24h|7d|30d|all)$")):
    return outcome_tracker.get_feature_scoreboard(timeframe)


@router.get("/recent", response_model=List[Dict[str, Any]])
def recent(limit: int = Query(100, ge=1, le=500),
           feature: Optional[str] = None,
           only_failures: bool = False,
           timeframe: str = Query("all", pattern="^(1h|24h|7d|30d|all)$")):
    return outcome_tracker.get_recent(limit, feature, only_failures, timeframe)


@router.get("/patterns", response_model=List[Dict[str, Any]])
def patterns(timeframe: str = Query("24h", pattern="^(1h|24h|7d|30d|all)$")):
    return outcome_tracker.detect_patterns(timeframe)


@router.post("/disable")
def disable(req: DisableRequest):
    outcome_tracker.disable(req.feature, req.reason)
    return {"status": "ok", "feature": req.feature, "disabled": True}


@router.post("/enable")
def enable(req: DisableRequest):
    outcome_tracker.enable(req.feature, req.reason)
    return {"status": "ok", "feature": req.feature, "disabled": False}


@router.delete("/reset")
def reset(feature: str):
    outcome_tracker.reset_feature(feature)
    return {"status": "ok", "feature": feature}
