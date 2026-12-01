"""Executes an ``ExecutionPlan``: expansions, graph filtering (with relaxation), text search, fusion."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .catalog import FieldCatalog
from .domain import Domain
from .interfaces import GraphHit, TextHit
from .plan import Constraint, Op
from .ranking import RankWeights, fuse
from .results import Evidence, Result
from .routing import ExecutionPlan
from .text import make_snippet

# How many text hits (chunks) to pull before grouping by entity. Chunks are per-record (e.g. per job),
# so we over-fetch relative to k to still have k distinct entities after grouping.
TEXT_OVERFETCH = 8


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

    def run(self, ex: ExecutionPlan, k: int) -> ExecutionResult:
        timer = _Timer()
        notes = list(ex.notes)
        entity = self.domain.entity(ex.target)

        with timer("expand"):
            graph_constraints = list(ex.graph) + [self._expand(c, ex.target, notes) for c in ex.expansions]

        graph_hits: list[GraphHit] | None = None
        partial = False
        if graph_constraints:
            with timer("graph"):
                graph_hits, partial = self._graph_with_relaxation(ex.target, graph_constraints, notes)
            if not graph_hits:
                return ExecutionResult([], notes, timer.timings)

        text_hits: list[TextHit] | None = None
        if ex.text_query:
            with timer("text"):
                restrict = [g.id for g in graph_hits] if graph_hits is not None else None
                text_hits = self.domain.text.search(
                    entity.collection,
                    ex.text_query,
                    limit=k * TEXT_OVERFETCH,
                    restrict_ids=restrict,
                    where=entity.text_where,
                )

        with timer("rank"):
            fused = fuse(graph_hits, text_hits, self.weights)[:k]
            cards = self.domain.graph.describe(ex.target, [f.id for f in fused])
            results = [self._to_result(f, ex, cards.get(f.id, {}), partial) for f in fused]
        return ExecutionResult(results, notes, timer.timings)

    # ------------------------------------------------------------------ stages

    def _expand(self, c: Constraint, target: str, notes: list[str]) -> Constraint:
        """Turn e.g. ``similar_company ~ PitchBook`` into ``employer IN [hits]`` via text search."""
        spec = self.catalog.get(c.field)
        assert spec and spec.expansion
        seed = c.value if isinstance(c.value, str) else " ".join(str(v) for v in (c.value or {}).values() if v)
        hits = self.domain.text.search(spec.expansion.collection, seed, limit=spec.expansion.top_n)
        ids, names = [], []
        for h in hits:
            if h.entity_id not in ids:
                ids.append(h.entity_id)
                names.append(h.meta.get("name", h.entity_id))
        notes.append(f"{c.field} '{seed[:60]}' expanded to {len(ids)} matches: {', '.join(names[:8])}…")
        return Constraint(
            field=spec.expansion.rewrite_to[target],
            op=Op.IN,
            value=names,
            resolved=ids,
            temporal=c.temporal,
            negate=c.negate,
            required=c.required,
            raw=c.raw,
        )

    def _graph_with_relaxation(
        self, target: str, constraints: list[Constraint], notes: list[str]
    ) -> tuple[list[GraphHit], bool]:
        """Run the graph query; if nothing matches, drop relaxable constraints one at a time.

        Relaxation order comes from the catalog (``relax_order``), so the domain decides what is
        "nice to have" (e.g. location) vs essential (e.g. employer).
        """
        active = list(constraints)
        relaxed = False
        while True:
            hits = self.domain.graph.find(target, active, self.max_graph_candidates)
            if hits:
                return hits, relaxed
            candidates = [
                c for c in active
                if c.required and (spec := self.catalog.get(c.field)) and spec.relax_order is not None
            ]
            if not candidates:
                if relaxed or active:
                    notes.append("No matches for the required constraints.")
                return [], relaxed
            drop = min(candidates, key=lambda c: self.catalog.get(c.field).relax_order)
            active.remove(drop)
            relaxed = True
            notes.append(f"No exact matches; relaxed '{drop.describe()}'. Results are partial matches.")

    # ------------------------------------------------------------------ output

    @staticmethod
    def _to_result(f, ex: ExecutionPlan, display: dict, partial: bool) -> Result:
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
            partial=partial,
            display=display,
            evidence=evidence,
            score_breakdown={k: round(v, 6) for k, v in f.breakdown.items()},
        )
