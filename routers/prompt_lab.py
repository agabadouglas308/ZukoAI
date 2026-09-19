from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import prompt_lab

router = APIRouter()


class RegisterRequest(BaseModel):
    feature: str = Field(..., min_length=1)
    variant_name: str = Field(..., min_length=1)
    prompt_text: str = Field(..., min_length=1)
    traffic_weight: float = 1.0


class StartExperimentRequest(BaseModel):
    feature: str = Field(..., min_length=1)
    base_prompt: str = Field(..., min_length=1)
    num_variants: int = 1


class LogResultRequest(BaseModel):
    feature: str
    variant_name: str
    success: bool
    duration_ms: float = 0.0
    role: str = "system"


class PromoteRequest(BaseModel):
    feature: str
    variant_name: str


@router.get("/experiments", response_model=List[Dict[str, Any]])
def list_experiments():
    return prompt_lab.list_experiments()


@router.get("/feature/{feature}", response_model=Dict[str, Any])
def get_feature(feature: str):
    return prompt_lab.get_feature(feature)


@router.post("/register")
def register(req: RegisterRequest):
    ok = prompt_lab.register(req.feature, req.variant_name,
                             req.prompt_text, req.traffic_weight)
    if not ok:
        raise HTTPException(status_code=500, detail="Registration failed")
    return {"status": "ok"}


@router.post("/start", response_model=Dict[str, Any])
def start(req: StartExperimentRequest):
    return prompt_lab.start_experiment(req.feature, req.base_prompt, req.num_variants)


@router.post("/log")
def log(req: LogResultRequest):
    prompt_lab.log_result(req.feature, req.variant_name, req.success,
                          req.duration_ms, req.role)
    return {"status": "ok"}


@router.post("/evaluate/{feature}", response_model=Dict[str, Any])
def evaluate(feature: str, force: bool = False):
    return prompt_lab.evaluate(feature, force=force)


@router.post("/promote")
def promote(req: PromoteRequest):
    if not prompt_lab.promote(req.feature, req.variant_name):
        raise HTTPException(status_code=404, detail="Variant not found")
    return {"status": "ok"}


@router.delete("/reset/{feature}")
def reset(feature: str, keep_control: bool = True):
    prompt_lab.reset_experiment(feature, keep_control=keep_control)
    return {"status": "ok"}
