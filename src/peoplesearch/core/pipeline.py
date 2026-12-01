"""The search pipeline: parse → resolve → route → execute.

``SearchResponse`` keeps the plan, route and per-result evidence, which is what a future
answer-synthesis (RAG) stage needs: it can consume a response and cite the evidence it carries.
"""

from __future__ import annotations

import time
from contextlib import nullcontext
from functools import partial

from starlette.concurrency import run_in_threadpool

from . import trace
from .backends import Backends
from .catalog import FieldKind
from .domain import Domain
from .executor import Executor
from .interfaces import QueryParser
from .resolution import TagResolver
from .results import SearchResponse
from .routing import route
from .synonyms import Synonyms
from .verify import Verifier, needs_verification

# Below this share of entities having a value, a strict filter on the field gets an explanatory note.
SPARSE_FIELD = 0.9


class SearchPipeline:
    def __init__(self, domain: Domain, parser: QueryParser, executor: Executor, backends: Backends = Backends(),
                 tags: TagResolver | None = None, verifier: Verifier | None = None,
                 verify_default: bool = False, total_deadline_ms: float = 900, hints_default: bool = False,
                 synonyms: Synonyms | None = None, soft_tags: bool = False, vector_from_query: bool = False):
        self.domain = domain
        self.parser = parser
        self.executor = executor
        self.tags = tags  # resolves TAGS constraints against corpus vocabularies
        self.backends = backends  # default for requests that don't choose their own
        self.verifier = verifier
        self.verify_default = verify_default  # whether requests that don't choose verify
        self.total_deadline_ms = total_deadline_ms  # request budget the verifier must fit in
        self.hints_default = hints_default  # whether the parser is shown matching vocabulary values
        # Experiment switch: TAGS constraints only rank, never filter. Tags miss many relevant records
        # (a health-tech company filed under software), so a hard tag filter caps recall.
        self.soft_tags = soft_tags
        # Latency switch: the vector half of text search embeds the raw query, which is prefetched while
        # the LLM parses, instead of the plan's text query, which can only be embedded after it.
        self.vector_from_query = vector_from_query
        self.synonyms = synonyms or Synonyms()  # equivalent names supplied as data (renames, nicknames)

    async def search(
        self, query: str, k: int = 25, target: str | None = None, backends: Backends | None = None,
        debug: bool = False, verify: bool | None = None, hints: bool | None = None,
    ) -> SearchResponse:
        """Run a search. ``debug=True`` also returns a trace of every intermediate step; ``verify``
        overrides whether the verifier rescores the top candidates, ``hints`` whether the parser is shown
        vocabulary values that contain words of the query."""
        with trace.tracing() if debug else nullcontext() as collected:
            response = await self._search(query, k, target, backends or self.backends, verify, hints)
        if collected is not None:
            response.trace = collected.events
        return response

    async def _search(self, query: str, k: int, target: str | None, backends: Backends,
                      verify: bool | None, hints: bool | None) -> SearchResponse:
        t0 = time.perf_counter()
        use_hints = self.hints_default if hints is None else hints
        note = self.tags.hints(query, target) if use_hints and self.tags else None
        plan = await (self.parser.parse(query, target, hints=note) if note else self.parser.parse(query, target))
        t_parse = time.perf_counter()
        # Start embedding the plan's text query now, so it overlaps tag resolution (its own embedding
        # call) instead of following it: on a cold cache they were two serial ~400 ms calls.
        prefetch = None if self.vector_from_query else getattr(self.domain.text, "prefetch", None)
        text_query = route(plan, self.domain.catalog, backends).text_query if prefetch else None
        if text_query:
            prefetch([text_query])
        plan = self.domain.resolver.resolve(self.synonyms.expand(plan))
        if self.tags:
            plan = await run_in_threadpool(self.tags.resolve, plan)
        if self.soft_tags:
            for c in plan.constraints:
                spec = self.domain.catalog.get(c.field)
                if spec is not None and spec.kind is FieldKind.TAGS and not c.negate:
                    c.required = False
        t_resolve = time.perf_counter()
        trace.record("resolve", plan=plan.model_dump(mode="json"))
        ex = route(plan, self.domain.catalog, backends)
        if self.vector_from_query and ex.text_query:
            ex.vector_text = query
        ex.notes.extend(self._coverage_notes(plan))
        trace.record("route", route=ex.route, execution_plan=ex.to_dict())
        use_verifier = self.verify_default if verify is None else verify
        notes: list[str] = []
        if use_verifier and self.verifier is None:
            notes.append("verifier skipped: not configured")
            use_verifier = False
        depth = self.verifier.depth if use_verifier else 0
        # Store clients are synchronous; keep them off the event loop.
        if plan.limit:  # "top 5 ...": the query's own count wins over a larger default k
            k = min(k, plan.limit)
        retrieval = await run_in_threadpool(self.executor.retrieve, ex, k, depth)
        t_verify = 0.0
        if use_verifier and retrieval.fused and needs_verification(ex, self.domain.catalog):
            remaining_ms = self.total_deadline_ms - (time.perf_counter() - t0) * 1000
            load_cards = partial(run_in_threadpool, self.domain.graph.cards, ex.target)
            verified = await self.verifier.rerank(query, retrieval.fused, load_cards, remaining_ms)
            retrieval.fused = verified.fused
            notes.extend(verified.notes)
            t_verify = verified.ms
        out = await run_in_threadpool(self.executor.finish, ex, retrieval, k)
        timings = {
            "parse": round((t_parse - t0) * 1000, 1),
            "resolve": round((t_resolve - t_parse) * 1000, 1),
            **out.timings_ms,
            **({"verify": t_verify} if t_verify else {}),
            "total": round((time.perf_counter() - t0) * 1000, 1),
        }
        return SearchResponse(
            query=query,
            route=ex.route,
            backends=backends.enabled,
            plan=plan,
            results=out.results,
            notes=plan.notes + out.notes + notes,
            timings_ms=timings,
        )

    def _coverage_notes(self, plan) -> list[str]:
        notes = []
        for c in plan.constraints:
            share = self.domain.field_coverage.get((plan.target, c.field))
            if c.required and not c.negate and share is not None and share < SPARSE_FIELD:
                notes.append(f"{c.field} is known for {share:.0%} of {plan.target} records; "
                             "those without a value were excluded.")
        return notes
