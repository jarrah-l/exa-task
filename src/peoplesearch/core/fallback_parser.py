"""Data-derived fallback parser: spots entity names with the gazetteer, no word lists.

It exists to bound latency. The LLM parser races it and wins when it answers in time; when it does
not, this plan still pins the names the corpus knows and leaves everything else to hybrid search
over the whole query.

Names are found as the longest n-grams of the query that the gazetteer (built from the corpus)
knows. Nothing else is interpreted: no roles, seniority, places or temporal cues. The target is
whatever the caller fixes, else the default one, because telling "companies like X" from "people at X"
would need a list of cue words.
"""

from __future__ import annotations

from .catalog import FieldCatalog
from .entity_resolver import EntityResolver
from .names import fold
from .plan import Constraint, Op, QueryPlan
from .text import STOPWORDS

MAX_NAME_TOKENS = 5
# A one-word name must be well-known: lots of ordinary words are also the name of some small company.
MIN_SINGLE_WORD_POPULARITY = 5


class FallbackParser:
    """Turns a query into name constraints (on the target's fields that take that node type) plus the whole query as text."""

    name = "fallback"

    def __init__(self, resolver: EntityResolver, catalog: FieldCatalog, default_target: str):
        self.resolver = resolver
        self.catalog = catalog
        self.default_target = default_target
        self.node_types = [n for n, node in resolver.model.nodes.items() if node.names]

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        return self.parse_sync(query, target)

    def _field_for(self, node_type: str, target: str) -> str | None:
        """The target's own (non-shorthand) field whose values name ``node_type`` nodes."""
        for spec in self.catalog.for_target(target):
            m = self.resolver.model.get(spec.name)
            if (m is not None and not m.via and Op.IN in spec.ops
                    and self.resolver.node_type(spec.name, target) == node_type):
                return spec.name
        return None

    def parse_sync(self, query: str, target: str | None = None) -> QueryPlan:
        target = target or self.default_target
        plan = QueryPlan(query=query, target=target, parser=self.name, text_query=query.strip() or None)
        for node_type, name, keys in self._mentions(fold(query).split()):
            field = self._field_for(node_type, target)
            if field:  # a name with no field on this target (a school, for companies) is left to text search
                plan.constraints.append(Constraint(field=field, op=Op.IN, value=[name], resolved=keys))
        return plan

    def _mentions(self, tokens: list[str]) -> list[tuple[str, str, list[str]]]:
        """Non-overlapping (node type, name, keys) hits, longest n-gram first."""
        taken = [False] * len(tokens)
        found: list[tuple[int, str, str, list[str]]] = []
        for n in range(min(MAX_NAME_TOKENS, len(tokens)), 0, -1):
            for i in range(len(tokens) - n + 1):
                if any(taken[i:i + n]):
                    continue
                phrase = " ".join(tokens[i:i + n])
                hit = self._lookup(phrase, n)
                if hit:
                    taken[i:i + n] = [True] * n
                    found.append((i, *hit))
        return [hit[1:] for hit in sorted(found)]

    def _lookup(self, phrase: str, n_tokens: int) -> tuple[str, str, list[str]] | None:
        if n_tokens == 1 and phrase in STOPWORDS:
            return None
        candidates = []
        for node_type in self.node_types:
            rules = self.resolver.names.normalizer(self.resolver.model.nodes[node_type].name_rules)
            hits = self.resolver.gaz.tables.get(node_type, {}).get(rules.normalize(phrase))
            if hits and (n_tokens > 1 or hits[0][1] >= MIN_SINGLE_WORD_POPULARITY):
                candidates.append((hits[0][1], node_type, [k for k, _ in hits]))
        if not candidates:
            return None
        _, node_type, keys = max(candidates, key=lambda c: c[0])  # a name that is both: the better-known one
        return node_type, phrase, keys
