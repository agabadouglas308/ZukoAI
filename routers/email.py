from fastapi import APIRouter
from pydantic import BaseModel
from email_agent import generate_email, generate_and_send

router = APIRouter()


class DraftRequest(BaseModel):
    topic: str
    tone: str = "professional"


class SendRequest(BaseModel):
    to_address: str
    subject: str
    topic: str
    tone: str = "professional"


@router.post("/draft")
async def draft_email(req: DraftRequest):
    body = generate_email(req.topic, req.tone)
    return {"body": body, "status": "ok"}


@router.post("/send")
async def send_email_endpoint(req: SendRequest):
    body = generate_and_send(
        to_address=req.to_address,
        subject=req.subject,
        topic=req.topic,
        tone=req.tone
    )
    return {"body": body, "sent_to": req.to_address, "status": "ok"}