"""Data-derived fallback parser: spots company and school names with the gazetteer, no word lists.

It exists to bound latency. The LLM parser races it and wins when it answers in time; when it does
not, this plan still pins the names the corpus knows and leaves everything else to hybrid search
over the whole query.

Names are found as the longest n-grams of the query that the gazetteer (built from the corpus)
knows. Nothing else is interpreted: no roles, seniority, places or temporal cues. The target is
whatever the caller fixes, else people, because telling "companies like X" from "people at X"
would need a list of cue words.
"""

from __future__ import annotations

from peoplesearch.core.plan import Constraint, Op, QueryPlan
from peoplesearch.core.text import STOPWORDS

from .catalog import COMPANY, PERSON
from .gazetteer import Gazetteer
from .normalize import fold, norm_company

MAX_NAME_TOKENS = 5
# A one-word name must be well-known: lots of ordinary words are also the name of some small company.
MIN_SINGLE_WORD_POPULARITY = 5


class FallbackParser:
    """Turns a query into employer / school / company constraints plus the whole query as text."""

    name = "fallback"

    def __init__(self, gazetteer: Gazetteer):
        self.gaz = gazetteer

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        return self.parse_sync(query, target)

    def parse_sync(self, query: str, target: str | None = None) -> QueryPlan:
        target = target or PERSON
        plan = QueryPlan(query=query, target=target, parser=self.name, text_query=query.strip() or None)
        company_field = "company" if target == COMPANY else "employer"
        for kind, name, keys in self._mentions(fold(query).split()):
            if kind == "school":
                if target == PERSON:  # for companies a school would need a staff/founder role we cannot guess
                    plan.constraints.append(Constraint(field="school", op=Op.IN, value=[name], resolved=keys))
            else:
                plan.constraints.append(Constraint(field=company_field, op=Op.IN, value=[name], resolved=keys))
        return plan

    def _mentions(self, tokens: list[str]) -> list[tuple[str, str, list[str]]]:
        """Non-overlapping (kind, name, keys) hits, longest n-gram first."""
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
        for kind, table in (("company", self.gaz.companies), ("school", self.gaz.schools)):
            key = norm_company(phrase) if kind == "company" else phrase
            hits = table.get(key)
            if hits and (n_tokens > 1 or hits[0][1] >= MIN_SINGLE_WORD_POPULARITY):
                candidates.append((hits[0][1], kind, [k for k, _ in hits]))
        if not candidates:
            return None
        _, kind, keys = max(candidates, key=lambda c: c[0])  # a name that is both: the better-known one
        return kind, phrase, keys
