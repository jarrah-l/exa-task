"""HTTP API: ``GET /search?q=...`` returns a ranked list of people or companies with evidence."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Query

from peoplesearch.app import build_pipeline
from peoplesearch.config import get_settings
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
    relax: bool = Query(True, description="if hard filters match nothing, drop relaxable ones and return partial matches"),
) -> SearchResponse:
    return await state["pipeline"].search(q, k or state["settings"].default_k, target=type, relax=relax)


@app.get("/health")
async def health() -> dict:
    return {"ok": "pipeline" in state}
