import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from job_searcher import search_jobs, analyse_fit, extract_email, write_cover_letter
from cv_generator import generate_cv

router = APIRouter()


class SearchRequest(BaseModel):
    job_title: str
    location: str = "Uganda"


class AnalyseRequest(BaseModel):
    job_description: str
    job_title: str


class CoverLetterRequest(BaseModel):
    job_description: str
    company_name: str
    role_name: str


class CVRequest(BaseModel):
    job_title: str
    job_description: str
    company_name: str


@router.post("/search")
async def search(req: SearchRequest):
    jobs = search_jobs(req.job_title, req.location)
    return {"jobs": jobs, "count": len(jobs), "status": "ok"}


@router.post("/analyse")
async def analyse(req: AnalyseRequest):
    score, analysis = analyse_fit(req.job_description, req.job_title)
    return {"score": score, "analysis": analysis, "status": "ok"}


@router.post("/extract-email")
async def get_email(req: AnalyseRequest):
    email = extract_email(req.job_description)
    return {"email": email, "found": email is not None, "status": "ok"}


@router.post("/cover-letter")
async def cover_letter(req: CoverLetterRequest):
    letter = write_cover_letter(req.job_description, req.company_name, req.role_name)
    return {"cover_letter": letter, "status": "ok"}


@router.post("/cv")
async def generate_cv_endpoint(req: CVRequest):
    filepath = generate_cv(req.job_title, req.job_description, req.company_name)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=500, detail="CV file was not created.")
    return FileResponse(
        filepath,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=os.path.basename(filepath)
    )