"""Abstract interfaces between the generic pipeline and its pluggable parts.

The core never imports a concrete store, model or corpus. A *domain* (see ``core.domain``) supplies
implementations of these protocols; infra modules supply reusable building blocks for them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, Sequence

import numpy as np

from .plan import Constraint, QueryPlan
from .results import Evidence


@dataclass
class GraphHit:
    id: str
    evidence: list[Evidence] = field(default_factory=list)
    soft_matches: int = 0  # how many soft (non-required) constraints this entity satisfied
    prior: float = 0.0  # query-independent quality prior, used only to break ties
    # For a plan with an Aggregate.COUNT constraint: how many distinct related records satisfied it.
    count: int | None = None


@dataclass
class TextHit:
    entity_id: str
    chunk_id: str
    text: str
    score: float
    meta: dict[str, Any] = field(default_factory=dict)
    vector: np.ndarray | None = None  # the stored embedding, when the store returns it (fetch does)


class GraphStore(Protocol):
    def find(self, target: str, constraints: Sequence[Constraint], limit: int) -> list[GraphHit]:
        """Entities of type ``target`` satisfying every required constraint (soft ones only score).

        If a constraint carries an ``aggregate``, each hit's ``count`` is set and hits come most first.
        """

    def describe(self, target: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        """Display fields for the given entities."""

    def cards(self, target: str, ids: Sequence[str]) -> dict[str, str]:
        """A short plain-text summary of each entity's facts, for a verifier to read (one round trip)."""


class TextStore(Protocol):
    def search(
        self,
        collection: str,
        text: str,
        limit: int,
        restrict_ids: Sequence[str] | None = None,
        where: str | None = None,
        vector: np.ndarray | None = None,
        mode: str = "hybrid",
    ) -> list[TextHit]:
        """Search one collection, best first. ``mode``: ``hybrid`` (dense + lexical), ``vector`` or ``lexical``.

        ``vector`` replaces the embedding of ``text`` for the dense half, e.g. a stored document's own
        vector for "more like this", which saves an embedding call.
        """

    def prefetch(self, texts: Sequence[str]) -> None:
        """Start embedding upcoming query texts in the background, so later searches don't wait."""

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        """Query vectors for several texts in a single (cached) embedding call, one row per text."""

    def fetch(self, collection: str, ids: Sequence[str]) -> list[TextHit]:
        """The stored chunks of the given entities (unscored)."""


class Scorer(Protocol):
    """Scores how well each document answers a query (e.g. a cross-encoder reranker)."""

    async def score(self, query: str, documents: list[str]) -> Scored | list[float]:
        """One score per document, in input order; higher is better. Raises on failure."""


@dataclass
class Scored:
    """A scorer's answer: one score per document, in input order, plus what the call cost."""

    scores: list[float]
    cost_usd: float | None = None  # as reported by the provider; None if unknown
    cached: int = 0  # how many scores came from a cache rather than the provider


class Embedder(Protocol):
    name: str  # identifies the model; vectors from different names are incompatible
    dim: int

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


class KeyValueCache(Protocol):
    """Persistent bytes cache for results of deterministic API calls (see infra.disk_cache)."""

    def get(self, key: str) -> bytes | None: ...

    def put(self, key: str, value: bytes) -> None: ...


class QueryParser(Protocol):
    name: str

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        """Turn a natural-language query into a plan. ``target`` forces the result entity type.

        Parsers that can use context also accept ``hints=``: a note on values the data has (see
        ``TagResolver.hints``)."""


class Resolver(Protocol):
    def resolve(self, plan: QueryPlan) -> QueryPlan:
        """Attach entity ids to constraint values (e.g. company names -> company keys)."""
