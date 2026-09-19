from fastapi import APIRouter
from pydantic import BaseModel
from calendar_events import (
    create_event, get_upcoming_events, delete_event,
    schedule_study_session, get_year_countdown, check_availability
)

router = APIRouter()


class CreateEventRequest(BaseModel):
    title: str
    date: str
    start_time: str
    end_time: str
    description: str = ""
    reminder_minutes: int = 30


class StudySessionRequest(BaseModel):
    subject: str
    date: str
    start_time: str
    duration_hours: int = 2


@router.get("/upcoming")
async def upcoming(days: int = 7):
    events, summary = get_upcoming_events(days)
    return {"events": events, "summary": summary, "status": "ok"}


@router.post("/create")
async def create(req: CreateEventRequest):
    result = create_event(
        req.title, req.date, req.start_time,
        req.end_time, req.description, req.reminder_minutes
    )
    if isinstance(result, str) and (result.startswith("AttributeError:") or result.startswith("Failed:")):
        return {"status": "error", "detail": result}
    return {"event_link": result, "status": "ok"}


@router.post("/study-session")
async def study_session(req: StudySessionRequest):
    result = schedule_study_session(req.subject, req.date, req.start_time, req.duration_hours)
    if isinstance(result, str) and (result.startswith("AttributeError:") or result.startswith("Failed:")):
        return {"status": "error", "detail": result}
    return {"event_link": result, "status": "ok"}


@router.delete("/{event_id}")
async def remove_event(event_id: str):
    result = delete_event(event_id)
    return {"result": result, "status": "ok"}


@router.get("/year-countdown")
async def year_countdown():
    result = get_year_countdown()
    return {**result, "status": "ok"}


@router.get("/availability")
async def availability(date: str, start_time: str, end_time: str):
    is_free = check_availability(date, start_time, end_time)
    return {"free": is_free, "status": "ok"}