from fastapi import FastAPI, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest,
)

LLM_REQUESTS = Counter("zuko_llm_requests_total", "LLM calls",
                       ["provider", "model", "status"])
LLM_LATENCY = Histogram("zuko_llm_latency_seconds", "LLM latency", ["provider"],
                        buckets=(0.25, 0.5, 1, 2, 5, 10, 30, 60))
LLM_FALLBACKS = Counter("zuko_llm_fallbacks_total", "Fallback served",
                        ["from_provider", "to_provider"])
HTTP_REQUESTS = Counter("zuko_http_requests_total", "HTTP requests",
                        ["method", "path", "status"])
HTTP_LATENCY = Histogram("zuko_http_latency_seconds", "HTTP latency",
                         ["method", "path"])
BRIEFING_SECTIONS = Counter("zuko_briefing_section_total", "Briefing sections",
                            ["section", "status"])
CALLS = Counter("zuko_calls_total", "Outbound calls", ["status"])
RATE_LIMIT_HITS = Counter("zuko_rate_limit_hits_total",
                          "Requests rejected by rate limiter", ["path"])


def setup_metrics(app: FastAPI):
    @app.get("/metrics", include_in_schema=False)
    async def metrics_endpoint() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
