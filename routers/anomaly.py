from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import anomaly_detector

router = APIRouter()


class PauseRequest(BaseModel):
    feature: str = Field(..., min_length=1)
    reason: str = "manual"
    minutes: int = 30


class ResumeRequest(BaseModel):
    feature: str = Field(..., min_length=1)


class ObserveRequest(BaseModel):
    feature: str
    metric: str
    value: float


class CounterRequest(BaseModel):
    feature: str
    counter_name: str
    value: float


@router.get("/baselines", response_model=List[Dict[str, Any]])
def baselines():
    return anomaly_detector.list_baselines()


@router.get("/alerts", response_model=List[Dict[str, Any]])
def alerts(status: str = "open", limit: int = Query(50, ge=1, le=500)):
    return anomaly_detector.list_alerts(status=status, limit=limit)


@router.get("/paused", response_model=List[Dict[str, Any]])
def paused():
    return anomaly_detector.list_paused()


@router.post("/pause")
def pause(req: PauseRequest):
    return anomaly_detector.pause(req.feature, req.reason, req.minutes)


@router.post("/resume")
def resume(req: ResumeRequest):
    return anomaly_detector.resume(req.feature)


@router.post("/observe")
def observe(req: ObserveRequest):
    return anomaly_detector.observe(req.feature, req.metric, req.value)


@router.post("/counter")
def counter(req: CounterRequest):
    return anomaly_detector.counter(req.feature, req.counter_name, req.value)


@router.get("/status/{feature}")
def feature_status(feature: str):
    return anomaly_detector.is_paused(feature)


@router.delete("/clear")
def clear():
    return anomaly_detector.clear_all()
