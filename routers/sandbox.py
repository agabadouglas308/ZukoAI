from fastapi import APIRouter
from pydantic import BaseModel
import sandbox_manager

router = APIRouter()


class RunRequest(BaseModel):
    command: str
    timeout: int = 60


class InstallRequest(BaseModel):
    tool_spec: dict
    timeout: int = 120


class TestRequest(BaseModel):
    task_command: str
    tool_spec: dict
    timeout: int = 60


class PromoteRequest(BaseModel):
    tool_spec: dict


@router.post("/run")
async def run(req: RunRequest):
    return sandbox_manager.run_in_sandbox(req.command, req.timeout)


@router.post("/install")
async def install(req: InstallRequest):
    return sandbox_manager.install_tool_in_sandbox(req.tool_spec, req.timeout)


@router.post("/test")
async def test(req: TestRequest):
    return sandbox_manager.test_task_in_sandbox(req.task_command, req.tool_spec, req.timeout)


@router.post("/promote")
async def promote(req: PromoteRequest):
    cmd = sandbox_manager.promote_tool_manual_command(req.tool_spec)
    return {"status": "success", "command": cmd}


@router.get("/logs")
async def logs(limit: int = 20):
    return {"logs": sandbox_manager.get_sandbox_logs(limit)}