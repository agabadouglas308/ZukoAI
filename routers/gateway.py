from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import message_gateway

router = APIRouter()


class SendRequest(BaseModel):
    channel: str = Field(..., pattern="^(email|telegram)$")
    to: str = Field(..., min_length=1)
    subject: str = ""
    body: str = Field(..., min_length=1)


class ApproveRequest(BaseModel):
    approval_id: int


class DraftRequest(BaseModel):
    message_id: int
    instruction: str = ""


class UpdateBodyRequest(BaseModel):
    approval_id: int
    new_body: str = Field(..., min_length=1)


@router.get("/messages", response_model=List[Dict[str, Any]])
def messages(direction: Optional[str] = None,
             channel: Optional[str] = None,
             triage_action: Optional[str] = None,
             limit: int = Query(50, ge=1, le=500)):
    return message_gateway.list_messages(
        direction=direction, channel=channel,
        triage_action=triage_action, limit=limit
    )


@router.get("/escalated", response_model=List[Dict[str, Any]])
def escalated(limit: int = Query(50, ge=1, le=500)):
    return message_gateway.list_escalated(limit=limit)


@router.post("/retriage/{message_id}")
def retriage(message_id: int):
    return message_gateway.retriage(message_id)


@router.get("/approvals", response_model=List[Dict[str, Any]])
def approvals(status: str = "pending", limit: int = Query(50, ge=1, le=500)):
    return message_gateway.list_approvals(status=status, limit=limit)


@router.post("/approve")
def approve(req: ApproveRequest):
    result = message_gateway.approve(req.approval_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/reject")
def reject(req: ApproveRequest):
    result = message_gateway.reject(req.approval_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/draft")
def draft(req: DraftRequest):
    result = message_gateway.draft_reply(req.message_id, req.instruction)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.put("/approval/body")
def update_body(req: UpdateBodyRequest):
    ok = message_gateway.update_approval_body(req.approval_id, req.new_body)
    if not ok:
        raise HTTPException(status_code=404, detail="Approval not found or already decided.")
    return {"status": "ok"}


@router.post("/send")
def send(req: SendRequest):
    if req.channel == "email":
        result = message_gateway.send_email(req.to, req.subject, req.body)
    else:
        result = message_gateway.send_telegram(req.to, req.body)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/poll-gmail")
def poll_gmail():
    return message_gateway.poll_gmail()


@router.post("/poll-telegram")
def poll_telegram():
    return message_gateway.poll_telegram()


@router.post("/watcher/start")
def watcher_start(interval_seconds: int = 180):
    return message_gateway.start_watcher(interval_seconds)


@router.post("/watcher/stop")
def watcher_stop():
    return message_gateway.stop_watcher()


@router.get("/watcher/status")
def watcher_status():
    return message_gateway.watcher_status()
