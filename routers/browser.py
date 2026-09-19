from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import os

import browser_agent

router = APIRouter()


class StartRequest(BaseModel):
    headless: bool = True


class NavigateRequest(BaseModel):
    url: str = Field(..., min_length=1)


class FillRequest(BaseModel):
    selector: str
    value: str


class ClickRequest(BaseModel):
    selector: str


class PrepareSubmitRequest(BaseModel):
    selector: str
    description: str = ""


class ApplicationRequest(BaseModel):
    job_url: str
    personal_info: Dict[str, str] = {}
    cv_path: str = ""


@router.post("/start")
def start(req: StartRequest):
    return browser_agent.start_session(headless=req.headless)


@router.post("/close")
def close():
    return browser_agent.close_session()


@router.get("/status")
def status():
    return browser_agent.status()


@router.post("/navigate")
def navigate(req: NavigateRequest):
    return browser_agent.navigate(req.url)


@router.get("/page")
def read_page():
    return browser_agent.read_page()


@router.post("/fill")
def fill(req: FillRequest):
    return browser_agent.fill_field(req.selector, req.value)


@router.post("/click")
def click(req: ClickRequest):
    return browser_agent.click_element(req.selector)


@router.post("/prepare-submit")
def prepare_submit(req: PrepareSubmitRequest):
    return browser_agent.prepare_submit(req.selector, req.description)


@router.post("/confirm-submit")
def confirm_submit():
    return browser_agent.confirm_pending()


@router.post("/cancel-pending")
def cancel_pending():
    return browser_agent.cancel_pending()


@router.get("/screenshot")
def screenshot():
    return browser_agent.screenshot()


@router.get("/screenshot/file/{filename}")
def screenshot_file(filename: str):
    safe = os.path.basename(filename)
    path = os.path.join(browser_agent.SCREENSHOT_DIR, safe)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(path, media_type="image/png")


@router.get("/last-application")
def get_last_application():
    return browser_agent.last_application()


@router.post("/apply")
def apply(req: ApplicationRequest):
    return browser_agent.prepare_application(
        job_url=req.job_url,
        personal_info=req.personal_info,
        cv_path=req.cv_path,
    )
