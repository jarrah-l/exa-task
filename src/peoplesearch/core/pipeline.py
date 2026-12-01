"""The search pipeline: parse → resolve → route → execute.

``SearchResponse`` keeps the plan, route and per-result evidence, which is what a future
answer-synthesis (RAG) stage needs: it can consume a response and cite the evidence it carries.
"""

from __future__ import annotations

import time
from contextlib import nullcontext

from starlette.concurrency import run_in_threadpool

from . import trace
from .backends import Backends
from .domain import Domain
from .executor import Executor
from .interfaces import QueryParser
from .resolution import TagResolver
from .results import SearchResponse
from .routing import route

# Below this share of entities having a value, a strict filter on the field gets an explanatory note.
SPARSE_FIELD = 0.9


class SearchPipeline:
    def __init__(self, domain: Domain, parser: QueryParser, executor: Executor, backends: Backends = Backends(),
                 tags: TagResolver | None = None):
        self.domain = domain
        self.parser = parser
        self.executor = executor
        self.tags = tags  # resolves TAGS constraints against corpus vocabularies
        self.backends = backends  # default for requests that don't choose their own

    async def search(
        self, query: str, k: int = 25, target: str | None = None, backends: Backends | None = None,
        debug: bool = False,
    ) -> SearchResponse:
        """Run a search. ``debug=True`` also returns a trace of every intermediate step."""
        with trace.tracing() if debug else nullcontext() as collected:
            response = await self._search(query, k, target, backends or self.backends)
        if collected is not None:
            response.trace = collected.events
        return response

    async def _search(self, query: str, k: int, target: str | None, backends: Backends) -> SearchResponse:
        t0 = time.perf_counter()
        plan = await self.parser.parse(query, target)
        t_parse = time.perf_counter()
        plan = self.domain.resolver.resolve(plan)
        if self.tags:
            plan = await run_in_threadpool(self.tags.resolve, plan)
        trace.record("resolve", plan=plan.model_dump(mode="json"))
        ex = route(plan, self.domain.catalog, backends)
        ex.notes.extend(self._coverage_notes(plan))
        trace.record("route", route=ex.route, execution_plan=ex.to_dict())
        # Store clients are synchronous; keep them off the event loop.
        out = await run_in_threadpool(self.executor.run, ex, k)
        timings = {
            "parse": round((t_parse - t0) * 1000, 1),
            **out.timings_ms,
            "total": round((time.perf_counter() - t0) * 1000, 1),
        }
        return SearchResponse(
            query=query,
            route=ex.route,
            backends=backends.enabled,
            plan=plan,
            results=out.results,
            notes=plan.notes + out.notes,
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
