from fastapi import APIRouter
from pydantic import BaseModel
from assignment_tracker import (
    add_assignment, get_assignments, mark_complete,
    delete_assignment, days_remaining, get_ai_help,
    get_semester_summary
)

router = APIRouter()


class AddAssignmentRequest(BaseModel):
    course: str
    title: str
    description: str
    due_date: str
    priority: str = "medium"


class AIHelpRequest(BaseModel):
    title: str
    description: str
    due_date: str


@router.get("")
async def list_assignments(status: str = None):
    rows = get_assignments(status)
    result = []
    for a in rows:
        result.append({
            "id": a[0], "course": a[1], "title": a[2],
            "description": a[3], "due_date": a[4],
            "priority": a[5], "status": a[6], "date_added": a[7],
            "days_remaining": days_remaining(a[4]),
        })
    return {"assignments": result, "status": "ok"}


@router.post("")
async def create_assignment(req: AddAssignmentRequest):
    add_assignment(req.course, req.title, req.description, req.due_date, req.priority)
    return {"status": "ok", "message": f"Assignment '{req.title}' added"}


@router.put("/{assignment_id}/complete")
async def complete_assignment(assignment_id: int):
    mark_complete(assignment_id)
    return {"status": "ok", "completed": assignment_id}


@router.delete("/{assignment_id}")
async def remove_assignment(assignment_id: int):
    delete_assignment(assignment_id)
    return {"status": "ok", "deleted": assignment_id}


@router.post("/ai-help")
async def ai_help(req: AIHelpRequest):
    help_text = get_ai_help(req.title, req.description, req.due_date)
    return {"help": help_text, "status": "ok"}


@router.get("/summary")
async def summary():
    result = get_semester_summary()
    return {**result, "status": "ok"}