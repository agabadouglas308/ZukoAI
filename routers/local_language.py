from fastapi import APIRouter
from pydantic import BaseModel
from local_writer import (
    write_content, translate_to_language,
    write_multilingual_post, get_common_phrases
)

router = APIRouter()


class WriteRequest(BaseModel):
    topic: str
    language: str
    content_type: str = "social_media"
    tone: str = "casual"


class TranslateRequest(BaseModel):
    text: str
    target_language: str


class MultilingualRequest(BaseModel):
    topic: str


@router.post("/write")
async def write(req: WriteRequest):
    content = write_content(req.topic, req.language, req.content_type, req.tone)
    return {"content": content, "language": req.language, "status": "ok"}


@router.post("/translate")
async def translate(req: TranslateRequest):
    translation = translate_to_language(req.text, req.target_language)
    return {"translation": translation, "target_language": req.target_language, "status": "ok"}


@router.post("/multilingual")
async def multilingual(req: MultilingualRequest):
    results = write_multilingual_post(req.topic)
    return {"posts": results, "status": "ok"}


@router.get("/phrases")
async def phrases(language: str = "Swahili"):
    result = get_common_phrases(language)
    return {"phrases": result, "language": language, "status": "ok"}