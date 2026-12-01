"""Resolve TAGS-kind constraints to the tag values that really exist in the corpus.

The parser says what the user means in descriptive words ("artificial intelligence"); the data says which
values exist. For every constraint whose field is a TAGS field with a vocabulary, the phrases are embedded
and matched to the nearest vocabulary values; the union becomes ``constraint.resolved``, which the graph
then matches exactly. All phrases of a plan share one embedding call.
"""

from __future__ import annotations

import logging
from typing import Callable, Mapping, Sequence

import numpy as np

from . import trace
from .catalog import FieldCatalog, FieldKind
from .plan import Constraint, QueryPlan
from .vocab import VocabIndex

log = logging.getLogger(__name__)

# Embeds a batch of query phrases in one call, through the query-embedding cache.
EmbedQueries = Callable[[Sequence[str]], np.ndarray]


class TagResolver:
    def __init__(self, catalog: FieldCatalog, vocabs: Mapping[str, VocabIndex], embed: EmbedQueries,
                 tau: float = 0.6, limit: int = 300):
        self.catalog = catalog
        self.vocabs = vocabs
        self.embed = embed
        self.tau = tau
        self.limit = limit

    def _tag_constraints(self, plan: QueryPlan) -> list[tuple[Constraint, VocabIndex, list[str]]]:
        found = []
        for c in plan.constraints:
            spec = self.catalog.get(c.field)
            if spec is None or spec.kind is not FieldKind.TAGS or not spec.vocab:
                continue
            phrases = [p.strip() for p in c.value if isinstance(p, str) and p.strip()] if isinstance(c.value, list) else []
            vocab = self.vocabs.get(spec.vocab)
            if phrases and vocab is not None:
                found.append((c, vocab, phrases))
        return found

    def resolve(self, plan: QueryPlan) -> QueryPlan:
        """Set ``resolved`` on each TAGS constraint (in place); unresolvable ones are left for the fallback."""
        work = self._tag_constraints(plan)
        if not work:
            return plan
        usable = [(c, v, p) for c, v, p in work if v.available]
        for c, _, _ in work:
            if not any(c is u[0] for u in usable):
                plan.notes.append(f"No tag vocabulary for {c.field}; matched on keywords instead.")
        if not usable:
            return plan
        phrases = list(dict.fromkeys(p for _, _, ps in usable for p in ps))
        vectors = dict(zip(phrases, self.embed(phrases)))
        events = []
        for c, vocab, ps in usable:
            matched: dict[str, float] = {}
            for p in ps:
                top = vocab.match(vectors[p], self.tau, self.limit)
                events.append({"field": c.field, "phrase": p,
                               "top": [{"value": v, "similarity": round(s, 4), "count": n} for v, s, n in top[:10]],
                               "matches": len(top)})
                for v, s, _ in top:
                    matched[v] = max(s, matched.get(v, 0.0))
            if matched:
                c.resolved = sorted(matched, key=matched.get, reverse=True)[: self.limit]
            else:
                plan.notes.append(f"No {c.field} tag is close enough to {ps}; matched on keywords instead.")
        trace.record("resolve.tags", tau=self.tau, limit=self.limit, phrases=events)
        return plan
