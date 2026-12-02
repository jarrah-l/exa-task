"""Executes an ``ExecutionPlan``: expansions, graph filtering, text search, fusion.

Hard constraints are strict: if nothing satisfies them the result is empty, with a note.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from . import trace
from .catalog import FieldCatalog
from .domain import Domain
from .interfaces import GraphHit, TextHit
from .plan import Constraint, Op
from .ranking import Fused, RankWeights, fuse
from .results import Evidence, Result
from .routing import ExecutionPlan
from .text import make_snippet

log = logging.getLogger(__name__)

# How many text hits (chunks) to pull before grouping by entity. Chunks are per related record,
# so we over-fetch relative to k to still have k distinct entities after grouping.
TEXT_OVERFETCH = 8
# Longest ranked lists kept in a debug trace; deeper ranks rarely matter and bloat the payload.
TRACE_DEPTH = 200


@dataclass
class Retrieval:
    """Fused candidates, best first, before the cut to k (so a verifier can rescore them)."""

    fused: list[Fused]
    notes: list[str] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    results: list[Result]
    notes: list[str] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)


class _Timer:
    def __init__(self) -> None:
        self.timings: dict[str, float] = {}

    def __call__(self, name: str):
        timer = self

        class _Span:
            def __enter__(self):
                self.t = time.perf_counter()

            def __exit__(self, *exc):
                timer.timings[name] = round((time.perf_counter() - self.t) * 1000, 1)

        return _Span()


class Executor:
    def __init__(self, domain: Domain, max_graph_candidates: int = 2000, weights: RankWeights = RankWeights()):
        self.domain = domain
        self.catalog: FieldCatalog = domain.catalog
        self.max_graph_candidates = max_graph_candidates
        self.weights = weights

    def speculate(self, query: str, targets: list[str], depth: int, mode: str | None = "hybrid") -> dict[str, list[TextHit]]:
        """Text search on the raw query for each possible target, run while the parser is still working.

        ``retrieve`` uses these hits in place of its own text search when the plan's text search would
        be scoped no further than by graph candidates (see ``_from_pool``).
        """
        if mode is None:
            return {}
        pools = {}
        for name in targets:
            entity = self.domain.entity(name)
            pools[name] = self.domain.text.search(entity.collection, query, limit=depth * TEXT_OVERFETCH,
                                                  where=entity.text_where, mode=mode)
        return pools

    def retrieve(self, ex: ExecutionPlan, k: int, depth: int = 0,
                 pool: list[TextHit] | None = None) -> Retrieval:
        """Run expansions, graph and text search and fuse. Keeps ``max(k, depth)`` candidates.

        ``pool`` is a speculative raw-query text search for this target (``speculate``)."""
        keep = max(k, depth)
        timer = _Timer()
        notes = list(ex.notes)
        entity = self.domain.entity(ex.target)
        # Embed the text query while expansion and the graph query run (matters for API embedders).
        if ex.text_query and ex.text_mode in ("hybrid", "vector"):
            self.domain.text.prefetch([ex.vector_text or ex.text_query])

        with timer("expand"):
            graph_constraints = list(ex.graph) + [self._expand(c, ex, notes) for c in ex.expansions]
        if not graph_constraints and not ex.text_query:
            notes.append("Nothing in the query can be served by the enabled backends.")
            return Retrieval([], notes, timer.timings)

        graph_hits: list[GraphHit] | None = None
        # With only soft constraints the graph cannot filter, only boost; text then picks candidates.
        graph_filters = any(c.required for c in graph_constraints)
        if graph_constraints:
            with timer("graph"):
                try:
                    graph_hits = self.domain.graph.find(ex.target, graph_constraints, self.max_graph_candidates)
                except Exception as e:  # noqa: BLE001 - a down graph store must not take search down with it
                    log.warning("graph search failed: %r", e)
                    notes.append(f"graph search unavailable ({type(e).__name__}); results ignore the filters "
                                 f"and come from text search alone")
                    graph_constraints, graph_filters = [], False
                    if not ex.text_query:
                        ex.text_query = ex.vector_text or None
        if graph_hits is not None:
            trace.record("graph", constraints=[c.model_dump(mode="json") for c in graph_constraints],
                         filters=any(c.required for c in graph_constraints), total=len(graph_hits),
                         lists={"graph": [_graph_hit(g) for g in graph_hits[:TRACE_DEPTH]]})
            if not graph_hits and graph_filters:
                notes.append("No matches for the required constraints.")
                return Retrieval([], notes, timer.timings)
        if not graph_filters and not ex.text_query and graph_constraints:
            graph_filters = True  # nothing else to rank by

        text_hits: list[TextHit] | None = None
        restrict = [g.id for g in graph_hits] if graph_hits is not None and graph_filters else None
        scoped = (self.domain.scoped_text_filter(ex.target, ex.text_temporal, graph_constraints)
                  if self.domain.scoped_text_filter else None)
        if pool is not None and not ex.text_temporal and not scoped:
            text_hits = self._from_pool(pool, restrict, keep)
            if text_hits is not None:
                notes.append("text search: used the speculative raw-query search")
        if ex.text_query and text_hits is None:
            with timer("text"):
                wheres = [w for w in (entity.text_where, entity.temporal_where.get(ex.text_temporal or ""), scoped) if w]
                vector = (self.domain.text.embed_query(ex.vector_text)
                          if ex.vector_text and ex.text_mode != "lexical" else None)
                text_hits = self.domain.text.search(
                    entity.collection,
                    ex.text_query,
                    vector=vector,
                    limit=keep * TEXT_OVERFETCH,
                    restrict_ids=restrict,
                    where=" AND ".join(f"({w})" for w in wheres) or None,
                    mode=ex.text_mode,
                )

        with timer("rank"):
            fused = fuse(graph_hits, text_hits, self.weights, graph_filters)
            trace.record("fuse", graph_filters=graph_filters, total=len(fused), k=k,
                         lists={"fused": [{"id": f.id, "score": round(f.score, 6), "breakdown": f.breakdown}
                                          for f in fused[:TRACE_DEPTH]]})
        return Retrieval(fused[:keep], notes, timer.timings)

    @staticmethod
    def _from_pool(pool: list[TextHit], restrict: list[str] | None, keep: int) -> list[TextHit] | None:
        """The speculative hits within the graph candidates, if they still name ``keep`` entities; else None
        (a search restricted to those candidates would find more, so it has to run)."""
        if restrict is None:
            return pool
        allowed = set(restrict)
        hits = [h for h in pool if h.entity_id in allowed]
        return hits if len({h.entity_id for h in hits}) >= keep else None

    def finish(self, ex: ExecutionPlan, retrieval: Retrieval, k: int) -> ExecutionResult:
        """Cut the (possibly reordered) candidates to ``k`` and describe only those."""
        timer = _Timer()
        with timer("describe"):
            fused = retrieval.fused[:k]
            cards = self.domain.graph.describe(ex.target, [f.id for f in fused])
            results = [self._to_result(f, ex, cards.get(f.id, {})) for f in fused]
        if trace.active():
            self._trace_names(ex.target)
        return ExecutionResult(results, retrieval.notes, {**retrieval.timings_ms, **timer.timings})

    # ------------------------------------------------------------------ stages

    def _expand(self, c: Constraint, ex: ExecutionPlan, notes: list[str]) -> Constraint:
        """Turn a ``similar`` constraint into an ``IN [hits]`` constraint on another field via text search."""
        spec = self.catalog.get(c.field)
        assert spec and spec.expansion
        seed = c.value if isinstance(c.value, str) else " ".join(str(v) for v in (c.value or {}).values() if v)
        seed_vector = None
        if c.resolved:
            # The exemplar is a known entity: search with its own description, which says far more
            # about what it does than its name, and its stored vector, which needs no embedding call.
            docs = self.domain.text.fetch(spec.expansion.collection, c.resolved[:1])
            if docs:
                seed, seed_vector = docs[0].text[:1000], docs[0].vector
        hits = self.domain.text.search(spec.expansion.collection, seed, limit=spec.expansion.top_n,
                                       vector=seed_vector, mode=ex.text_mode)
        ids, names = [], []
        for h in hits:
            if h.entity_id not in ids:
                ids.append(h.entity_id)
                names.append(h.meta.get("name", h.entity_id))
        label = c.value.get("name", seed) if isinstance(c.value, dict) else seed
        notes.append(f"{c.field} '{label[:60]}' expanded to {len(ids)} matches: {', '.join(names[:8])}…")
        trace.record("expand", field=c.field, seed=seed[:300], seeded_by="stored entity" if seed_vector is not None
                     else "text", collection=spec.expansion.collection, rewritten_to=spec.expansion.rewrite_to[ex.target],
                     lists={"expansion": [{"id": i, "name": n} for i, n in zip(ids, names)]})
        return Constraint(
            field=spec.expansion.rewrite_to[ex.target],
            op=Op.IN,
            value=names,
            resolved=ids,
            temporal=c.temporal,
            negate=c.negate,
            required=c.required,
            raw=c.raw,
        )

    def _trace_names(self, target: str) -> None:
        """Add display names for every entity in the trace's ranked lists, so a debugger can read them."""
        ids = {hit["id"] for event in trace.current().events for hits in event.get("lists", {}).values()
               for hit in hits}
        cards = self.domain.graph.describe(target, list(ids))
        trace.record("names", names={i: card.get("name") for i, card in cards.items()})

    # ------------------------------------------------------------------ output

    @staticmethod
    def _to_result(f, ex: ExecutionPlan, display: dict) -> Result:
        evidence: list[Evidence] = list(f.graph.evidence) if f.graph else []
        for chunk in f.text[:2]:
            evidence.append(
                Evidence(
                    kind="text",
                    text=make_snippet(chunk.text, ex.text_query or ""),
                    source=chunk.meta.get("kind"),
                )
            )
        return Result(
            id=f.id,
            type=ex.target,
            score=round(f.score, 6),
            display=display,
            evidence=evidence,
            score_breakdown={k: round(v, 6) for k, v in f.breakdown.items()},
        )


def _graph_hit(g: GraphHit) -> dict:
    hit = {"id": g.id, "soft_matches": g.soft_matches, "prior": g.prior, "evidence": [e.text for e in g.evidence]}
    if g.count is not None:
        hit["count"] = g.count
    return hit
