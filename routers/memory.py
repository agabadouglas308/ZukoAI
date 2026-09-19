from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from memory import (
    get_recent_memory, save_fact, get_facts, get_memory_summary,
    clear_all_memory, ask_ai_with_memory, search_facts, _get_db_path
)
import sqlite3
import vector_memory

router = APIRouter()


class SaveFactRequest(BaseModel):
    fact: str
    category: str = "general"
    role: str = "member"
    collection_type: str = "personal"


class AskRequest(BaseModel):
    prompt: str
    role: str = "member"


class SearchRequest(BaseModel):
    query: str
    role: str = "member"
    top_k: int = 5
    collection_type: str = "personal"


class PromoteRequest(BaseModel):
    message_id: int
    role: str = "member"


@router.get("/recent")
async def recent(role: str = "member", limit: int = 10):
    rows = get_recent_memory(role, limit)
    return {"messages": [{"id": r[0], "role": r[1], "message": r[2], "timestamp": r[3]} for r in rows], "status": "ok"}


@router.get("/facts")
async def facts(role: str = "member", limit: int = 10, collection_type: str = "personal"):
    rows = get_facts(role, limit, collection_type)
    return {"facts": [{"fact": r[0], "category": r[1], "timestamp": r[2]} for r in rows], "status": "ok"}


@router.post("/facts")
async def add_fact(req: SaveFactRequest):
    save_fact(req.role, req.fact, req.category, req.collection_type)
    return {"status": "ok", "message": "Fact saved"}


@router.post("/search")
async def search(req: SearchRequest):
    results = search_facts(req.role, req.query, req.top_k, req.collection_type)
    return {"results": results, "status": "ok"}


@router.post("/promote")
async def promote(req: PromoteRequest):
    conn = sqlite3.connect(_get_db_path(req.role))
    cursor = conn.cursor()
    cursor.execute("SELECT role, message FROM chat_history WHERE id = ?", (req.message_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Message not found")
    message_role, message = row
    vector_memory.add_to_long_term(message, req.role, "promoted", "personal")
    return {"status": "ok", "message": "Promoted to long-term"}


@router.get("/summary")
async def summary(role: str = "member"):
    result = get_memory_summary(role)
    return {**result, "status": "ok"}


@router.post("/ask")
async def ask(req: AskRequest):
    reply, context = ask_ai_with_memory(req.prompt, req.role)
    return {"reply": reply, "context": context, "status": "ok"}


@router.delete("/clear")
async def clear(role: str = "member"):
    clear_all_memory(role)
    return {"status": "ok", "message": f"All memory for {role} cleared"}


@router.get("/team")
async def team_memory(role: str = "member", limit: int = 10):
    entries = vector_memory.get_all_long_term(role, limit, "team")
    return {"team_facts": entries, "status": "ok"}


@router.post("/team/add")
async def add_team_memory(req: SaveFactRequest):
    vector_memory.add_to_long_term(req.fact, req.role, req.category, "team")
    return {"status": "ok", "message": "Team memory added"}


@router.get("/classified")
async def classified_memory(role: str = "member", limit: int = 10):
    entries = vector_memory.get_all_long_term(role, limit, "classified")
    return {"classified_facts": entries, "status": "ok"}


@router.post("/classified/add")
async def add_classified_memory(req: SaveFactRequest):
    vector_memory.add_to_long_term(req.fact, req.role, req.category, "classified")
    return {"status": "ok", "message": "Classified memory added"}