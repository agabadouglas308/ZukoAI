from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging
import goal_engine

logger = logging.getLogger(__name__)
router = APIRouter()


class DecomposeRequest(BaseModel):
    goal: str


class ApproveRequest(BaseModel):
    goal_id: str


@router.post("/decompose")
async def decompose(req: DecomposeRequest):
    try:
        plan = goal_engine.decompose_goal(req.goal)
        if not goal_engine.validate_plan(plan):
            raise HTTPException(status_code=400, detail="Invalid plan generated")
        goal_id = goal_engine.create_goal_record(req.goal, plan)
        return {"status": "success", "goal_id": goal_id, "plan": plan}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Decompose error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/approve")
async def approve(req: ApproveRequest):
    try:
        goal = goal_engine.get_goal(req.goal_id)
        if not goal:
            raise HTTPException(status_code=404, detail="Goal not found")
        goal_engine.execute_goal(req.goal_id)
        return {"status": "success", "message": "Goal executed"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Approve error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_goals():
    return {"goals": goal_engine.list_goals()}


@router.get("/{goal_id}")
async def get_goal(goal_id: str):
    goal = goal_engine.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    return goal


@router.delete("/{goal_id}")
async def delete_goal(goal_id: str):
    goal_engine.delete_goal(goal_id)
    return {"status": "success"}