"""middleware.py — request logging and cost tracking, applied to every request.

Middleware is code that wraps every request: it runs before the endpoint's
function, and again after it.

    CostMiddleware         adds up what the answers cost; reports each in an X-Cost-USD header
    RequestLogMiddleware   writes one line per request to the log

An endpoint that spends money says so by setting `request.state.cost_usd`.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("eka.api")


# ─── Running totals ─────────────────────────────────────────────────────────

class Usage:
    """How many questions have been answered since the server started, and their cost."""

    def __init__(self) -> None:
        self.one_at_a_time = threading.Lock()     # two requests must not update the totals at once
        self.queries = 0
        self.total_cost_usd = 0.0

    def add(self, cost_usd: float) -> None:
        with self.one_at_a_time:
            self.queries += 1
            self.total_cost_usd += cost_usd

    def snapshot(self) -> dict:
        with self.one_at_a_time:
            cost_per_query = self.total_cost_usd / self.queries if self.queries else 0.0
            return {
                "queries": self.queries,
                "total_cost_usd": self.total_cost_usd,
                "cost_per_query_usd": cost_per_query,
            }


# ─── Cost tracking ──────────────────────────────────────────────────────────

class CostMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)         # run the endpoint

        cost = getattr(request.state, "cost_usd", None)
        if cost is not None:
            request.app.state.usage.add(cost)
            response.headers["X-Cost-USD"] = f"{cost:.6f}"

        return response


# ─── Request log ────────────────────────────────────────────────────────────

class RequestLogMiddleware(BaseHTTPMiddleware):
    """One JSON line per request.

    The question text is never logged: questions put to HR can be personal.
    """

    async def dispatch(self, request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        request.state.request_id = request_id

        started = time.perf_counter()
        status_code = 500                           # what is logged if the endpoint crashes

        try:
            response = await call_next(request)     # run the endpoint
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            milliseconds = round((time.perf_counter() - started) * 1000, 1)
            logger.info(json.dumps({
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": status_code,
                "latency_ms": milliseconds,
                "cost_usd": getattr(request.state, "cost_usd", None),
            }))
