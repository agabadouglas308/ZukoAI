from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import hitl_queue

router = APIRouter()


class ProposeRequest(BaseModel):
    source: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    description: str = ""
    payload: Dict[str, Any] = {}
    risk_level: str = "medium"


class DecideRequest(BaseModel):
    proposal_id: int
    decided_by: str = "user"


class UpdatePayloadRequest(BaseModel):
    proposal_id: int
    payload: Dict[str, Any]


@router.get("/pending", response_model=List[Dict[str, Any]])
def pending(source: Optional[str] = None, limit: int = Query(100, ge=1, le=500)):
    return hitl_queue.list_pending(source=source, limit=limit)


@router.get("/history", response_model=List[Dict[str, Any]])
def history(limit: int = Query(100, ge=1, le=500)):
    return hitl_queue.list_history(limit=limit)


@router.get("/stats", response_model=Dict[str, Any])
def stats():
    return hitl_queue.stats()


@router.get("/proposal/{proposal_id}", response_model=Dict[str, Any])
def get_one(proposal_id: int):
    result = hitl_queue.get(proposal_id)
    if not result:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    return result


@router.post("/propose")
def propose(req: ProposeRequest):
    result = hitl_queue.propose(
        source=req.source, title=req.title,
        description=req.description, payload=req.payload,
        risk_level=req.risk_level,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.put("/payload")
def update_payload(req: UpdatePayloadRequest):
    ok = hitl_queue.update_payload(req.proposal_id, req.payload)
    if not ok:
        raise HTTPException(status_code=404, detail="Proposal not found or already decided.")
    return {"status": "ok"}


@router.post("/approve")
def approve(req: DecideRequest):
    result = hitl_queue.approve(req.proposal_id, decided_by=req.decided_by)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/reject")
def reject(req: DecideRequest):
    result = hitl_queue.reject(req.proposal_id, decided_by=req.decided_by)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.delete("/history")
def clear_history():
    return hitl_queue.clear_history()
