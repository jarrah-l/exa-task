"""Fusing graph and text signals into one ranked list.

We use reciprocal-rank fusion (RRF) rather than mixing raw scores: graph "scores" are counts and
priors while text scores come from a hybrid reranker, and their scales are not comparable. RRF only
needs ranks, is robust, and is cheap. Weights below are starting heuristics, to be tuned with evals.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .interfaces import GraphHit, TextHit

RRF_K = 60  # standard RRF damping constant


@dataclass(frozen=True)
class RankWeights:
    text: float = 1.0
    # Order within the graph candidate set is only soft-match count + a prior, so it is a weak signal
    # whenever a text query exists to say what the user actually cares about.
    graph_with_text: float = 0.35
    graph_alone: float = 1.0
    # Bonus per satisfied soft constraint, in RRF units, so it reorders but rarely dominates.
    soft_match: float = 0.5


@dataclass
class Fused:
    id: str
    score: float
    breakdown: dict[str, float] = field(default_factory=dict)
    graph: GraphHit | None = None
    text: list[TextHit] = field(default_factory=list)


def _rrf(rank: int) -> float:
    return 1.0 / (RRF_K + rank)


def aggregate_text(hits: list[TextHit]) -> dict[str, list[TextHit]]:
    """Group chunk hits by entity, keeping hit order (best first). An entity's rank is its best chunk's."""
    by_entity: dict[str, list[TextHit]] = {}
    for h in hits:
        by_entity.setdefault(h.entity_id, []).append(h)
    return by_entity


def fuse(
    graph_hits: list[GraphHit] | None,
    text_hits: list[TextHit] | None,
    weights: RankWeights = RankWeights(),
    graph_filters: bool = True,
) -> list[Fused]:
    """Combine the two signal lists.

    If the graph applied hard constraints (``graph_filters``), its hits are the candidate set and text
    only reorders them. Otherwise text hits are the candidates and graph hits (soft matches only)
    just boost the ones they share.
    """
    text_by_entity = aggregate_text(text_hits or [])
    text_rank = {eid: i for i, eid in enumerate(text_by_entity)}
    fused: list[Fused] = []

    if graph_hits is not None and not graph_filters:
        boosts = {g.id: g for g in graph_hits if g.soft_matches}
        for eid, chunks in text_by_entity.items():
            b = {"text": weights.text * _rrf(text_rank[eid])}
            g = boosts.get(eid)
            if g:
                b["soft"] = weights.soft_match * g.soft_matches * _rrf(0)
            fused.append(Fused(eid, sum(b.values()), b, g, chunks))
    elif graph_hits is not None:
        if text_hits is not None and any(g.count is not None for g in graph_hits):
            # A counted query ranks by count, which would drown out the text signal entirely ("engineers
            # who worked at the most big tech companies" would rank a technical writer with 4 employers
            # above an engineer with 3). So here the text query decides who qualifies, among the
            # graph candidates, and the count orders them.
            graph_hits = [g for g in graph_hits if g.id in text_rank]
        w_graph = weights.graph_with_text if text_hits is not None else weights.graph_alone
        for i, g in enumerate(graph_hits):
            b = {"graph": w_graph * _rrf(i)}
            if g.soft_matches:
                b["soft"] = weights.soft_match * g.soft_matches * _rrf(0)
            if g.id in text_rank:
                b["text"] = weights.text * _rrf(text_rank[g.id])
            fused.append(Fused(g.id, sum(b.values()), b, g, text_by_entity.get(g.id, [])))
    else:
        for eid, chunks in text_by_entity.items():
            b = {"text": weights.text * _rrf(text_rank[eid])}
            fused.append(Fused(eid, sum(b.values()), b, None, chunks))

    for f in fused:
        if f.graph is not None and f.graph.count is not None:
            # The user asked to rank by a count ("hire the most from Meta"), so the count leads and
            # the RRF terms, which always sum to well under 1, only break ties between equal counts.
            f.breakdown["count"] = float(f.graph.count)
            f.score += f.graph.count
    fused.sort(key=lambda f: f.score, reverse=True)
    return fused
