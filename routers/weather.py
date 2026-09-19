from fastapi import APIRouter
from weather import get_current_weather, get_forecast

router = APIRouter()


@router.get("/current")
async def current_weather():
    result = get_current_weather()
    if isinstance(result, dict):
        return {**result, "status": "ok"}
    return {"summary": result, "status": "error"}


@router.get("/forecast")
async def weather_forecast():
    result = get_forecast()
    return {"forecast": result, "status": "ok"}