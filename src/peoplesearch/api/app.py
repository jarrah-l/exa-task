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
    verify: bool | None = Query(None, description="rescore the top candidates with the reranker (default: server setting)"),
    hints: bool | None = Query(None, description="show the parser vocabulary values matching the query's words (default: server setting)"),
) -> SearchResponse:
    try:
        chosen = Backends.parse(backends) if backends is not None else None
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return await state["pipeline"].search(q, k or state["settings"].default_k, target=type, backends=chosen,
                                           debug=debug, verify=verify, hints=hints)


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
