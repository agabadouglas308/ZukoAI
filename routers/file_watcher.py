from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import threading
import file_watcher

router = APIRouter()


class FolderRequest(BaseModel):
    path: str = Field(..., min_length=1)


class FolderIDRequest(BaseModel):
    folder_id: int


class ProposalIDRequest(BaseModel):
    proposal_id: int


class BuildRequest(BaseModel):
    file_id: int
    force_action: str = ""


@router.get("/folders", response_model=List[Dict[str, Any]])
def list_folders():
    return file_watcher.list_folders()


@router.post("/folders")
def register_folder(req: FolderRequest):
    result = file_watcher.register_folder(req.path)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.delete("/folders/{folder_id}")
def unregister_folder(folder_id: int):
    return file_watcher.unregister_folder(folder_id)


@router.post("/scan")
def scan_now():
    """Run a scan with a hard ceiling. Aborts after 25 seconds."""
    result_box = {}
    error_box = {}

    def run():
        try:
            result_box["data"] = file_watcher.scan_folders()
        except Exception as e:
            error_box["error"] = str(e)

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout=25)

    if t.is_alive():
        raise HTTPException(status_code=504,
                            detail="Scan took longer than 25 seconds. The folder is too large. Add a smaller subfolder or raise MAX_SCAN_FILES.")
    if "error" in error_box:
        raise HTTPException(status_code=500, detail=error_box["error"])
    return result_box.get("data", {"new_files": 0})


@router.get("/files", response_model=List[Dict[str, Any]])
def list_files(status: Optional[str] = None, limit: int = Query(50, ge=1, le=500)):
    return file_watcher.list_files(limit=limit, status=status)


@router.get("/proposals", response_model=List[Dict[str, Any]])
def list_proposals(status: str = "pending", limit: int = Query(50, ge=1, le=500)):
    return file_watcher.list_proposals(status=status, limit=limit)


@router.post("/proposal/build")
def build(req: BuildRequest):
    result = file_watcher.build_proposal(req.file_id, force_action=req.force_action)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/proposal/execute")
def execute(req: ProposalIDRequest):
    result = file_watcher.execute_proposal(req.proposal_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/proposal/dismiss")
def dismiss(req: ProposalIDRequest):
    result = file_watcher.dismiss_proposal(req.proposal_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/watcher/start")
def watcher_start(interval: int = 30):
    return file_watcher.start_watcher(interval)


@router.post("/watcher/stop")
def watcher_stop():
    return file_watcher.stop_watcher()


@router.get("/watcher/status")
def watcher_status():
    return file_watcher.watcher_status()
