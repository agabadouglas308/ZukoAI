"""
Rate limiting for zukoAI.

Global default: 60 requests / minute, keyed by API key (or IP if no key).
Tighter per-route limits via @limiter.limit(...) on expensive routes.

Storage: in-memory for a single worker. Set ZUKO_REDIS_URL (or config.py
redis_url) for multi-worker deployments.
"""
import hashlib

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from config import get_settings


def _key_func(request: Request) -> str:
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return "key:" + hashlib.sha256(api_key.encode()).hexdigest()[:16]
    return "ip:" + get_remote_address(request)


def _storage_uri() -> str:
    try:
        redis_url = get_settings().redis_url
    except AttributeError:
        redis_url = None
    return redis_url or "memory://"


limiter = Limiter(
    key_func=_key_func,
    default_limits=["60/minute"],
    storage_uri=_storage_uri(),
    headers_enabled=True,
)


async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    try:
        import metrics
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        metrics.RATE_LIMIT_HITS.labels(path).inc()
    except Exception:
        pass

    retry_after = getattr(exc, "retry_after", None) or 60
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded", "retry_after_seconds": retry_after},
        headers={"Retry-After": str(retry_after)},
    )
