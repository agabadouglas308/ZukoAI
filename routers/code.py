from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from code_generator import generate_code, run_python_code, explain_code, improve_code, get_code_history
import code_tester

router = APIRouter()


class GenerateRequest(BaseModel):
    prompt: str
    language: str = "Python"


class VerifiedGenerateRequest(BaseModel):
    prompt: str
    language: str = "Python"
    max_attempts: int = 3


class RunRequest(BaseModel):
    code: str


class ExplainRequest(BaseModel):
    code: str


class ImproveRequest(BaseModel):
    code: str
    improvement_request: str


@router.post("/generate")
async def generate(req: GenerateRequest):
    code = generate_code(req.prompt, req.language)
    return {"code": code, "language": req.language, "status": "ok"}


@router.post("/generate-verified")
async def generate_verified(req: VerifiedGenerateRequest):
    try:
        result = code_tester.generate_verified_code(req.prompt, req.language, req.max_attempts)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification failed: {e}")


@router.post("/run")
async def run(req: RunRequest):
    success, output = run_python_code(req.code)
    return {"success": success, "output": output, "status": "ok"}


@router.post("/explain")
async def explain(req: ExplainRequest):
    explanation = explain_code(req.code)
    return {"explanation": explanation, "status": "ok"}


@router.post("/improve")
async def improve(req: ImproveRequest):
    improved = improve_code(req.code, req.improvement_request)
    return {"improved_code": improved, "status": "ok"}


@router.get("/history")
async def history():
    rows = get_code_history()
    result = [{"prompt": r[0], "language": r[1], "date_added": r[2]} for r in rows]
    return {"history": result, "status": "ok"}
