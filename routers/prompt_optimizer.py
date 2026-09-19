from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import prompt_optimizer

router = APIRouter()


class OptimizeRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=5000)
    mode: str = Field(default="clarify", pattern="^(clarify|expand|constrain|formalize)$")
    target_feature: str = ""
    context: str = ""


class OptimizeMultiRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=5000)
    modes: Optional[List[str]] = None
    target_feature: str = ""


@router.post("/optimize", response_model=Dict[str, Any])
def optimize(req: OptimizeRequest):
    result = prompt_optimizer.optimize(
        prompt=req.prompt, mode=req.mode,
        target_feature=req.target_feature, context=req.context,
    )
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/optimize-multi", response_model=Dict[str, Any])
def optimize_multi(req: OptimizeMultiRequest):
    results = prompt_optimizer.optimize_multiple(
        prompt=req.prompt, modes=req.modes,
        target_feature=req.target_feature,
    )
    return {"results": results}


@router.get("/history", response_model=List[Dict[str, Any]])
def history(limit: int = Query(50, ge=1, le=500), mode: Optional[str] = None):
    return prompt_optimizer.history(limit=limit, mode=mode)


@router.delete("/clear")
def clear(feature_id: Optional[int] = None):
    prompt_optimizer.clear(feature_id)
    return {"status": "ok"}
