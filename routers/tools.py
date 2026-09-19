from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import tool_discovery

router = APIRouter()


class ProposeRequest(BaseModel):
    command: str
    role: str = "member"


class ToolActionRequest(BaseModel):
    tool_id: str


class RetryRequest(BaseModel):
    tool_id: str
    role: str = "member"


@router.post("/propose")
async def propose(req: ProposeRequest):
    try:
        proposal = tool_discovery.propose_tool(req.command, req.role)
        return {"status": "success", "proposal": proposal}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pending")
async def pending():
    return {"tools": tool_discovery.get_pending_tools()}


@router.post("/approve")
async def approve(req: ToolActionRequest):
    return tool_discovery.approve_tool(req.tool_id)


@router.post("/test")
async def test(req: ToolActionRequest):
    return tool_discovery.test_tool(req.tool_id)


@router.post("/promote")
async def promote(req: ToolActionRequest):
    return tool_discovery.promote_tool(req.tool_id)


@router.post("/retry")
async def retry(req: RetryRequest):
    return tool_discovery.retry_original_task(req.tool_id, req.role)