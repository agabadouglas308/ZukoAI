from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from typing import List
import os
import uuid
import logging

from command_centre import process_command
import vision_helper

router = APIRouter()
logger = logging.getLogger(__name__)

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".ts", ".xml", ".log"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
DOC_EXTENSIONS = {".pdf", ".docx"}


def _read_text_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed reading {path}: {e}")
        return ""


def _read_bytes(path: str) -> bytes:
    try:
        with open(path, "rb") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed reading bytes from {path}: {e}")
        return b""


def _build_attachment_context(saved_paths, user_command):
    """
    For each file, produce a description that will be added to the prompt.
    Images -> Agnes vision model
    PDF/DOCX -> text extraction
    Text -> raw read
    """
    parts = []
    for path in saved_paths:
        ext = os.path.splitext(path)[1].lower()
        name = os.path.basename(path)

        if ext in IMAGE_EXTENSIONS:
            data = _read_bytes(path)
            if not data:
                parts.append(f"Image '{name}': could not be read.")
                continue
            description = vision_helper.describe_image(data, name, user_command)
            if description:
                parts.append(f"Image '{name}' analysis:\n{description}")
            else:
                parts.append(f"Image '{name}': vision model unavailable.")

        elif ext == ".pdf":
            data = _read_bytes(path)
            text = vision_helper.transcribe_pdf_text(data)
            if text:
                parts.append(f"PDF '{name}' extracted text:\n{text[:4000]}")
            else:
                parts.append(f"PDF '{name}': could not extract text.")

        elif ext == ".docx":
            data = _read_bytes(path)
            text = vision_helper.transcribe_docx_text(data)
            if text:
                parts.append(f"DOCX '{name}' extracted text:\n{text[:4000]}")
            else:
                parts.append(f"DOCX '{name}': could not extract text.")

        elif ext in TEXT_EXTENSIONS:
            text = _read_text_file(path)
            if text:
                parts.append(f"File '{name}' contents:\n{text[:4000]}")
            else:
                parts.append(f"File '{name}': empty or unreadable.")

        else:
            parts.append(f"File '{name}': unsupported type '{ext}'.")

    return "\n\n".join(parts)


class CommandRequest(BaseModel):
    command: str
    role: str = "member"


@router.post("")
async def handle_command_json(req: CommandRequest):
    captured = {"feature": "general"}

    def capture(event_type, message, feature):
        if event_type == "result":
            captured["feature"] = feature

    result = process_command(req.command, callback=capture, role=req.role)
    return {"response": result, "feature": captured["feature"], "status": "ok"}


@router.post("/upload")
async def handle_command_upload(
    command: str = Form(...),
    role: str = Form(default="member"),
    files: List[UploadFile] = File(default=[]),
):
    try:
        saved_paths = []
        if files:
            os.makedirs("uploads", exist_ok=True)
            for file in files:
                file_path = f"uploads/{uuid.uuid4()}_{file.filename}"
                with open(file_path, "wb") as f:
                    f.write(await file.read())
                saved_paths.append(file_path)

        enriched = command
        if saved_paths:
            attachment_context = _build_attachment_context(saved_paths, command)
            if attachment_context:
                enriched = f"{command}\n\n--- Attached context ---\n{attachment_context}"

        captured = {"feature": "general"}

        def capture(event_type, message, feature):
            if event_type == "result":
                captured["feature"] = feature

        result = process_command(enriched, callback=capture, role=role)
        return {"response": result, "feature": captured["feature"], "status": "ok"}

    except Exception as e:
        logger.error("Upload command failed", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
