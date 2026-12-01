"""Response models. Results carry their evidence so a later answer-synthesis (RAG) stage can cite them."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .plan import QueryPlan


class Evidence(BaseModel):
    kind: Literal["graph", "text"]
    text: str
    field: str | None = None  # constraint field this evidences (graph), if any
    source: str | None = None  # e.g. "position", "profile" chunk kind, for citations


class Result(BaseModel):
    id: str
    type: str  # entity type of this result, e.g. "person" or "company"
    score: float
    display: dict[str, Any] = Field(default_factory=dict)
    evidence: list[Evidence] = Field(default_factory=list)
    score_breakdown: dict[str, float] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    query: str
    route: str
    backends: list[str] = Field(default_factory=list)  # retrieval systems this search was allowed to use
    plan: QueryPlan
    results: list[Result]
    notes: list[str] = Field(default_factory=list)
    timings_ms: dict[str, float] = Field(default_factory=dict)
    # Intermediate steps, in order, when requested with debug=true (see core.trace); null otherwise.
    trace: list[dict[str, Any]] | None = None
