"""HTTP API: ``GET /search?q=...`` returns a ranked list of people or companies with evidence.

``GET /`` serves a single-page debugging UI over the same endpoint (``static/debug.html``).
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from starlette.concurrency import run_in_threadpool

from peoplesearch.app import build_pipeline, warm_graph_from_cache
from peoplesearch.config import get_settings
from peoplesearch.core.backends import Backends
from peoplesearch.core.results import SearchResponse
from peoplesearch.core.verify import RerankOverrides

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    state["pipeline"] = build_pipeline(settings)
    state["settings"] = settings
    await state["pipeline"].warm_up()
    if settings.graph_warmup_plans:
        # Before serving, not alongside: run concurrently, it slowed the first minute of real queries.
        await run_in_threadpool(warm_graph_from_cache, state["pipeline"], settings)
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
    verify: bool | None = Query(None, description="rescore the top candidates with the reranker (default: server setting)"),
    hints: bool | None = Query(None, description="show the parser vocabulary values matching the query's words (default: server setting)"),
    rerank: str | None = Query(
        None, description="rerank with this OpenRouter rerank model (turns the verifier on), or 'none' to turn it off"),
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
    overrides = None
    if rerank is not None and rerank.lower() == "none":
        verify = False
    elif any(v is not None for v in (rerank, rerank_depth, rerank_weight, rerank_chars)):
        overrides = RerankOverrides(rerank, rerank_depth, rerank_weight, rerank_chars)
    return await state["pipeline"].search(q, k or state["settings"].default_k, target=type, backends=chosen,
                                           debug=debug, verify=verify, hints=hints, rerank=overrides,
                                           deadline_ms=deadline_ms)


@app.get("/record")
async def record(type: str = Query(..., description="entity type"), id: str = Query(..., description="entity id")) -> dict:
    """Everything the text store holds for one entity: its profile and every related record, as indexed."""
    domain = state["pipeline"].domain
    if type not in domain.entities:
        raise HTTPException(status_code=404, detail=f"unknown type {type!r}")
    entity = domain.entities[type]
    hits = await run_in_threadpool(domain.text.fetch, entity.collection, [id])
    return {"id": id, "type": type, "chunks": [
        {"chunk_id": h.chunk_id, "text": h.text, **{k: v for k, v in h.meta.items() if v not in (None, "")}}
        for h in sorted(hits, key=lambda h: h.chunk_id)]}


@app.get("/health")
async def health() -> dict:
    """Liveness, plus the process's memory so growth across queries is easy to watch."""
    out: dict = {"ok": "pipeline" in state}
    try:
        status = Path("/proc/self/status").read_text().splitlines()
        fields = dict(line.split(":", 1) for line in status if ":" in line)
        out["rss_mb"] = int(fields["VmRSS"].split()[0]) // 1024
        out["threads"] = int(fields["Threads"])
    except (OSError, KeyError, ValueError):  # not Linux
        pass
    if "pipeline" in state:
        out["lance_cache_mb"] = round(state["pipeline"].domain.text.cache_bytes() / 2**20, 1)
    return out


@app.get("/", include_in_schema=False)
async def debug_ui() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "debug.html")
