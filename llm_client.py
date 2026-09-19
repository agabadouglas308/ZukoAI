from __future__ import annotations
import asyncio, logging, random, time
from dataclasses import dataclass
import httpx

import metrics
from config import get_settings

log = logging.getLogger(__name__)
RETRYABLE = {408, 409, 429, 500, 502, 503, 504}


class ProviderError(Exception):
    def __init__(self, provider, status, message):
        self.provider, self.status, self.message = provider, status, message
        super().__init__(f"[{provider}] {status}: {message}")

    @property
    def retryable(self):
        return self.status is None or self.status in RETRYABLE


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    api_key: str
    model: str
    timeout: float = 30.0


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    latency_ms: int
    fallback_used: bool


def _chain() -> list[Provider]:
    s = get_settings()
    out: list[Provider] = []
    if s.groq_api_key:
        out.append(Provider("groq", "https://api.groq.com/openai/v1",
                            s.groq_api_key, "llama-3.3-70b-versatile"))
    if s.cerebras_api_key:
        out.append(Provider("cerebras", "https://api.cerebras.ai/v1",
                            s.cerebras_api_key, "llama-3.3-70b"))
    if s.openrouter_api_key:
        out.append(Provider("openrouter", "https://openrouter.ai/api/v1",
                            s.openrouter_api_key,
                            "meta-llama/llama-3.3-70b-instruct:free"))
    if not out:
        raise RuntimeError("No LLM provider configured.")
    return out


async def _post(client, p, messages, temperature, max_tokens) -> str:
    r = await client.post(
        f"{p.base_url}/chat/completions",
        headers={"Authorization": f"Bearer {p.api_key}"},
        json={"model": p.model, "messages": messages,
              "temperature": temperature, "max_tokens": max_tokens},
        timeout=p.timeout,
    )
    if r.status_code >= 400:
        raise ProviderError(p.name, r.status_code, r.text[:200])
    return r.json()["choices"][0]["message"]["content"]


async def _post_with_retries(client, p, messages, temperature, max_tokens,
                              max_retries=2) -> str:
    last = None
    for attempt in range(max_retries + 1):
        try:
            return await _post(client, p, messages, temperature, max_tokens)
        except httpx.TimeoutException as e:
            last = ProviderError(p.name, None, f"timeout: {e}")
            if attempt == max_retries:
                raise last
        except ProviderError as e:
            last = e
            if not e.retryable or attempt == max_retries:
                raise
        delay = min(2 ** attempt, 8) + random.uniform(0, 0.5)
        log.warning("llm.retry", extra={"extra_fields": {
            "provider": p.name, "attempt": attempt + 1,
            "status": last.status, "sleep_s": round(delay, 2)}})
        await asyncio.sleep(delay)
    raise last


async def chat(messages, *, temperature=0.7, max_tokens=512) -> LLMResult:
    chain = _chain()
    started = time.perf_counter()
    last_err = None

    async with httpx.AsyncClient() as client:
        for idx, p in enumerate(chain):
            try:
                text = await _post_with_retries(
                    client, p, messages, temperature, max_tokens)
                latency_ms = int((time.perf_counter() - started) * 1000)

                metrics.LLM_REQUESTS.labels(p.name, p.model, "ok").inc()
                metrics.LLM_LATENCY.labels(p.name).observe(latency_ms / 1000)

                if idx > 0:
                    metrics.LLM_FALLBACKS.labels(chain[0].name, p.name).inc()
                    log.warning("llm.fallback_used", extra={"extra_fields": {
                        "primary": chain[0].name, "served_by": p.name}})

                return LLMResult(text, p.name, p.model, latency_ms, idx > 0)
            except (ProviderError, httpx.HTTPError) as e:
                last_err = e
                metrics.LLM_REQUESTS.labels(p.name, p.model, "error").inc()
                log.error("llm.provider_failed", extra={"extra_fields": {
                    "provider": p.name, "error": str(e)[:300]}})

    raise RuntimeError(f"All LLM providers failed. Last: {last_err}")


async def generate_text(prompt: str, **kwargs) -> str:
    r = await chat([{"role": "user", "content": prompt}], **kwargs)
    return r.text
