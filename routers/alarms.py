from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from alarm_system import get_alarms, add_alarm, delete_alarm, start_alarm_scheduler

router = APIRouter()


class AddAlarmRequest(BaseModel):
    label: str
    message: str
    alarm_time: str
    alarm_type: str = "one_time"
    day_of_week: int | None = None


@router.get("")
async def list_alarms():
    alarms = get_alarms()
    result = []
    for a in alarms:
        result.append({
            "id": a[0], "label": a[1], "message": a[2],
            "alarm_time": a[3], "alarm_type": a[4],
            "day_of_week": a[5] if len(a) > 5 else None,
            "status": a[6] if len(a) > 6 else "active",
        })
    return {"alarms": result, "status": "ok"}


@router.post("")
async def create_alarm(req: AddAlarmRequest):
    try:
        add_alarm(req.label, req.message, req.alarm_time, req.alarm_type)
        start_alarm_scheduler()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "ok", "message": f"Alarm '{req.label}' set for {req.alarm_time}"}


@router.delete("/{alarm_id}")
async def remove_alarm(alarm_id: int):
    delete_alarm(alarm_id)
    return {"status": "ok", "deleted": alarm_id}