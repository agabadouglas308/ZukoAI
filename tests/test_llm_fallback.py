import httpx, pytest, respx
from llm_client import chat

GROQ = "https://api.groq.com/openai/v1/chat/completions"
CEREBRAS = "https://api.cerebras.ai/v1/chat/completions"
OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
OK = {"choices": [{"message": {"content": "hi"}}]}


@respx.mock
async def test_primary_ok():
    route = respx.post(GROQ).mock(return_value=httpx.Response(200, json=OK))
    r = await chat([{"role": "user", "content": "hi"}])
    assert r.provider == "groq" and not r.fallback_used
    assert route.call_count == 1


@respx.mock
async def test_falls_through_on_429():
    respx.post(GROQ).mock(return_value=httpx.Response(429))
    respx.post(CEREBRAS).mock(return_value=httpx.Response(503))
    respx.post(OPENROUTER).mock(return_value=httpx.Response(200, json=OK))
    r = await chat([{"role": "user", "content": "hi"}])
    assert r.provider == "openrouter" and r.fallback_used


@respx.mock
async def test_all_down_raises():
    for u in (GROQ, CEREBRAS, OPENROUTER):
        respx.post(u).mock(return_value=httpx.Response(500))
    with pytest.raises(RuntimeError, match="All LLM providers failed"):
        await chat([{"role": "user", "content": "hi"}])
