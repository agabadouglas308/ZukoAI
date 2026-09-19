from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import plugin_manager

router = APIRouter()


class SuggestRequest(BaseModel):
    task: str = Field(..., min_length=1)


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1)
    package: str = Field(..., min_length=1)
    entry_module: str = Field(..., min_length=1)
    entry_function: Optional[str] = None
    description: str = ""
    capabilities: List[str] = []


class InstallRequest(BaseModel):
    name: str = Field(..., min_length=1)


class InvokeRequest(BaseModel):
    name: str = Field(..., min_length=1)
    args: List[Any] = []
    kwargs: Dict[str, Any] = {}


class EnsureRequest(BaseModel):
    task: str = Field(..., min_length=1)
    auto_propose: bool = True


@router.get("/list", response_model=List[Dict[str, Any]])
def list_plugins():
    return plugin_manager.list_plugins()


@router.get("/installs", response_model=List[Dict[str, Any]])
def list_installs(limit: int = Query(50, ge=1, le=500)):
    return plugin_manager.list_installs(limit=limit)


@router.post("/suggest", response_model=Dict[str, Any])
def suggest(req: SuggestRequest):
    result = plugin_manager.suggest_plugin(req.task)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/register")
def register(req: RegisterRequest):
    return plugin_manager.register_plugin(
        name=req.name, package=req.package,
        entry_module=req.entry_module,
        entry_function=req.entry_function,
        description=req.description,
        capabilities=req.capabilities,
    )


@router.post("/install")
def install(req: InstallRequest):
    result = plugin_manager.install_plugin(req.name)
    if result.get("status") == "error":
        raise HTTPException(status_code=500, detail=result.get("error") or "Install failed.")
    return result


@router.post("/invoke")
def invoke(req: InvokeRequest):
    try:
        result = plugin_manager.invoke_plugin(req.name, *req.args, **req.kwargs)
        return {"status": "ok", "result": str(result)[:1000]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ensure")
def ensure(req: EnsureRequest):
    return plugin_manager.ensure_capability(req.task, auto_propose=req.auto_propose)


@router.post("/unload")
def unload():
    return plugin_manager.unload_all()
