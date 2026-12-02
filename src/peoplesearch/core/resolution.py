"""Resolve TAGS-kind constraints to the tag values that really exist in the corpus.

The parser says what the user means in descriptive words ("artificial intelligence"); the data says which
values exist. For every constraint whose field is a TAGS field with a vocabulary, the phrases are embedded
and matched to the nearest vocabulary values; the union becomes ``constraint.resolved``, which the graph
then matches exactly. A phrase that already is a vocabulary value uses the vector stored at ingest; the
others share one embedding call, so a plan made only of real values resolves with no API call at all.

``hints`` is the other direction: before the parser runs, it lists the values that contain words of the
query, plus (when an in-process embedder and its vectors exist) the values nearest the whole query, so the
parser can answer with values the data really has.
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
                 tau: float = 0.7, limit: int = 300, local_embed: EmbedQueries | None = None,
                 hint_neighbours: int = 8, sibling_share: float | None = None, max_share: float | None = None):
        self.catalog = catalog
        self.vocabs = vocabs
        self.embed = embed
        self.tau = tau
        self.limit = limit
        self.local_embed = local_embed  # in-process model for hints; None means word matches only
        self.hint_neighbours = hint_neighbours
        # Optional, both tuned on train: admit values most of whose carriers the matches already cover
        # (sibling_share), and drop similarity-only matches carried by more than max_share of records.
        self.sibling_share = sibling_share
        self.max_share = max_share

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
        vectors: dict[tuple[str, str], np.ndarray] = {}
        missing: list[str] = []
        for _, vocab, ps in usable:
            for p in ps:
                stored = vocab.vector(p)
                if stored is not None:
                    vectors[(vocab.name, p)] = stored
                elif p not in missing:
                    missing.append(p)
        if missing:
            embedded = dict(zip(missing, self.embed(missing)))
            for _, vocab, ps in usable:
                for p in ps:
                    vectors.setdefault((vocab.name, p), embedded.get(p))
        events = []
        for c, vocab, ps in usable:
            matched: dict[str, float] = {}
            exact = {vocab.has(p) for p in ps} - {None}
            for p in ps:
                top = vocab.match(vectors[(vocab.name, p)], self.tau, self.limit)
                if self.max_share is not None:  # a very common label admits too much on similarity alone
                    top = [t for t in top if t[0] in exact or (vocab.share(t[0]) or 0.0) <= self.max_share]
                events.append({"field": c.field, "phrase": p, "embedded": p in missing,
                               "top": [{"value": v, "similarity": round(s, 4), "count": n} for v, s, n in top[:10]],
                               "matches": len(top)})
                for v, s, _ in top:
                    matched[v] = max(s, matched.get(v, 0.0))
            if matched:
                c.resolved = sorted(matched, key=matched.get, reverse=True)[: self.limit]
                if self.sibling_share is not None:
                    siblings = vocab.siblings(c.resolved, self.sibling_share, self.limit)
                    c.resolved += siblings
                    events.append({"field": c.field, "siblings": siblings[:20], "added": len(siblings)})
            else:
                plan.notes.append(f"No {c.field} tag is close enough to {ps}; matched on keywords instead.")
        trace.record("resolve.tags", tau=self.tau, limit=self.limit, embedded=len(missing), phrases=events)
        return plan

    def hints(self, query: str, target: str | None = None) -> str | None:
        """Vocabulary values containing words of the query, as a note for the parser; None if there are none."""
        fields_by_vocab: dict[str, list[str]] = {}
        for f in self.catalog:
            if f.kind is FieldKind.TAGS and f.vocab and (target is None or target in f.targets):
                fields_by_vocab.setdefault(f.vocab, []).append(f.name)
        lines = []
        query_vector = None
        for name, fields in fields_by_vocab.items():
            vocab = self.vocabs.get(name)
            if vocab is None:
                continue
            found = dict(vocab.containing(query))
            if self.local_embed is not None and vocab.has_local:
                if query_vector is None:
                    query_vector = self.local_embed([query])[0]
                for value, _, count in vocab.nearest_local(query_vector, self.hint_neighbours):
                    found.setdefault(value, count)
            found = list(found.items())
            if found:
                lines.append(f"- {', '.join(fields)}: " + ", ".join(f'"{v}" ({n})' for v, n in found))
        if not lines:
            return None
        trace.record("resolve.hints", lines=lines)
        return ("Values in the data containing words of the query (record count). Use the ones that fit the "
                "user's meaning as they are, and add a descriptive phrase only for what they miss:\n" + "\n".join(lines))
