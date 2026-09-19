import logging, time, uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from slowapi.errors import RateLimitExceeded
from starlette.middleware.base import BaseHTTPMiddleware

from config import validate_runtime_config
from logging_setup import configure_logging, request_id_var
from metrics import HTTP_LATENCY, HTTP_REQUESTS, setup_metrics
from rate_limit import limiter, rate_limit_handler
from security import require_api_key

log = logging.getLogger("zuko.http")


class RequestContext(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        token = request_id_var.set(rid)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)

        elapsed = time.perf_counter() - started
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        HTTP_REQUESTS.labels(request.method, path, str(response.status_code)).inc()
        HTTP_LATENCY.labels(request.method, path).observe(elapsed)
        response.headers["X-Request-ID"] = rid
        log.info("request.completed", extra={"extra_fields": {
            "method": request.method, "path": path,
            "status": response.status_code, "duration_ms": int(elapsed * 1000)}})
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    validate_runtime_config()
    try:
        from phone_caller import init_db
        init_db()
    except Exception as e:
        log.warning("init_db skipped: %s", e)
    yield


app = FastAPI(title="zukoAI", lifespan=lifespan)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)

app.add_middleware(RequestContext)
setup_metrics(app)


@app.get("/health")
async def health():
    return {"status": "ok"}


try:
    from routers import briefing, phone
    app.include_router(phone.router, prefix="/api/phone",
                       dependencies=[Depends(require_api_key)])
    app.include_router(briefing.router, prefix="/api/briefing",
                       dependencies=[Depends(require_api_key)])
except ImportError as e:
    log.warning("Some routers not loaded: %s", e)
