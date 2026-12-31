"""main.py — the EKA service: ask a question over HTTP, get the six-field answer.

Run with (from the eka folder; without a token the service refuses every request):

    $env:EKA_API_TOKEN = "choose-a-token"          (PowerShell)
    uvicorn src.api.main:app --port 8000

Endpoints:

    GET  /health    is the service up? needs no token
    POST /ask       {"question": "..."} → the six-field Answer (ADR 0002)
    GET  /usage     how many questions so far, and what they cost

/ask and /usage need the header  "Authorization: Bearer <token>".

/ask answers with the same pipeline class the evaluation runs
(src/rag/naive_rag.py), so what is measured is what is served.
"""
from __future__ import annotations

import logging
import threading

from fastapi import Depends, FastAPI, HTTPException, Request, status

from src.api.auth import require_token
from src.api.middleware import CostMiddleware, RequestLogMiddleware, Usage
from src.pipeline.models import Answer, Question
from src.rag.naive_rag import RagPipeline
from src.workbench.config import PipelineConfig, offline_config
from src.workbench.projects import projects

logger = logging.getLogger("eka.api")


def serving_config() -> PipelineConfig:
    """The configuration /ask serves.

    Until a measured configuration is chosen, that is the offline stand-ins.
    """
    return offline_config()


def create_app(pipeline: RagPipeline | None = None) -> FastAPI:
    """Build the service.

    A test passes its own pipeline. The real service builds one on first use.
    """
    show_request_log()

    app = FastAPI(title="Enterprise Knowledge Assistant", version="0.1.0")
    app.state.pipeline = pipeline
    app.state.usage = Usage()

    # Middleware wraps every request. The one added last runs first,
    # so the request log wraps the cost tracking.
    app.add_middleware(CostMiddleware)
    app.add_middleware(RequestLogMiddleware)

    one_at_a_time = threading.Lock()

    def get_pipeline() -> RagPipeline:
        """Build the index on first use. Only once, even if two requests arrive together."""
        with one_at_a_time:
            if app.state.pipeline is None:
                corpus_folder = projects()["northwind"].corpus_dir
                app.state.pipeline = RagPipeline.from_folder(corpus_folder, serving_config())
            return app.state.pipeline

    # ─── GET /health ────────────────────────────────────────────────────────

    @app.get("/health")
    def health() -> dict:
        pipeline_now = app.state.pipeline
        config = pipeline_now.config if pipeline_now else serving_config()

        return {
            "status": "ok",
            "schema_version": Answer.model_fields["schema_version"].default,
            "mode": "offline stand-ins" if config.is_fake() else "live",
            "config": config.hash(),
            "index_ready": pipeline_now is not None,
        }

    # ─── POST /ask ──────────────────────────────────────────────────────────

    @app.post("/ask", response_model=Answer, dependencies=[Depends(require_token)])
    def ask(body: Question, request: Request) -> Answer:
        try:
            answer = get_pipeline().ask(body.question)
        except Exception:
            # The details go to the log. The caller gets a plain message, never a traceback.
            request_id = getattr(request.state, "request_id", "?")
            logger.exception("ask failed (request %s)", request_id)
            sorry = "The assistant could not answer just now. Please try again."
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, sorry) from None

        request.state.cost_usd = answer.cost_usd       # the cost middleware reads this
        return answer

    # ─── GET /usage ─────────────────────────────────────────────────────────

    @app.get("/usage", dependencies=[Depends(require_token)])
    def usage() -> dict:
        return app.state.usage.snapshot()

    return app


def show_request_log() -> None:
    """Send the request log to the console, unless something else already handles it."""
    logger.setLevel(logging.INFO)

    something_else_handles_it = logger.handlers or logging.getLogger().handlers
    if something_else_handles_it:
        return

    to_console = logging.StreamHandler()
    to_console.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s"))
    logger.addHandler(to_console)


app = create_app()
