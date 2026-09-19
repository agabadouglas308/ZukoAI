from fastapi import APIRouter, Query
from typing import Optional, List, Dict, Any
import reflection_engine

router = APIRouter()


@router.get("/list", response_model=List[Dict[str, Any]])
def list_all(feature: Optional[str] = None, limit: int = Query(100, ge=1, le=500)):
    return reflection_engine.list_reflections(feature=feature, limit=limit)


@router.get("/features", response_model=List[str])
def list_features():
    return reflection_engine.list_features()


@router.get("/lessons", response_model=List[str])
def get_lessons(feature: str, limit: int = Query(3, ge=1, le=20)):
    return reflection_engine.get_lessons(feature, limit)


@router.delete("/clear")
def clear(feature: Optional[str] = None):
    reflection_engine.clear_reflections(feature)
    return {"status": "ok", "message": "Cleared." if not feature else f"Cleared {feature}."}
