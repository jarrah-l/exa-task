"""HTTP API: ``GET /search?q=...`` returns a ranked list of people or companies with evidence.

``GET /`` serves a single-page debugging UI over the same endpoint (``static/debug.html``).
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from peoplesearch.app import build_pipeline
from peoplesearch.config import get_settings
from peoplesearch.core.backends import Backends
from peoplesearch.core.results import SearchResponse

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    state["pipeline"] = build_pipeline(settings)
    state["settings"] = settings
    yield
    state.clear()


app = FastAPI(title="peoplesearch", lifespan=lifespan)


@app.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, description="natural-language query"),
    k: int = Query(None, ge=1, le=200, description="number of results"),
    type: Literal["person", "company"] | None = Query(None, description="force the result type"),
    backends: str | None = Query(
        None, description="comma-separated subset of vector,lexical,graph to use (default: server setting)"
    ),
    debug: bool = Query(False, description="also return a trace of every intermediate step"),
    rerank: str | None = Query(
        None, description="rerank the top candidates with this OpenRouter rerank model, or 'none' to skip "
                          "(default: server setting)"),
    rerank_depth: int | None = Query(None, ge=1, le=500, description="how many fused candidates to rerank"),
    rerank_weight: float | None = Query(
        None, ge=0, le=1, description="share of the final score from the reranker (1 = reranker order only)"),
    rerank_chars: int | None = Query(None, ge=50, le=4000, description="cut each reranked card to this many characters"),
    deadline_ms: int | None = Query(
        None, ge=100, le=30000, description="request latency budget the reranker must fit in (default: server)"),
) -> SearchResponse:
    try:
        chosen = Backends.parse(backends) if backends is not None else None
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    pipeline = state["pipeline"]
    enabled = None if rerank is None else rerank.lower() != "none"
    verify = pipeline.with_overrides(enabled=enabled, model=rerank if enabled else None, depth=rerank_depth,
                                     weight=rerank_weight, max_chars=rerank_chars)
    return await pipeline.search(q, k or state["settings"].default_k, target=type, backends=chosen,
                                 debug=debug, verify=verify, deadline_ms=deadline_ms)


@app.get("/health")
async def health() -> dict:
    return {"ok": "pipeline" in state}


@app.get("/", include_in_schema=False)
async def debug_ui() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "debug.html")
