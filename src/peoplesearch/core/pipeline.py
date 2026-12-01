"""The search pipeline: parse → resolve → route → execute.

``SearchResponse`` keeps the plan, route and per-result evidence, which is what a future
answer-synthesis (RAG) stage needs: it can consume a response and cite the evidence it carries.
"""

from __future__ import annotations

import time

from starlette.concurrency import run_in_threadpool

from .domain import Domain
from .executor import Executor
from .interfaces import QueryParser
from .results import SearchResponse
from .routing import route


class SearchPipeline:
    def __init__(self, domain: Domain, parser: QueryParser, executor: Executor):
        self.domain = domain
        self.parser = parser
        self.executor = executor

    async def search(
        self, query: str, k: int = 25, target: str | None = None, relax: bool = True
    ) -> SearchResponse:
        t0 = time.perf_counter()
        plan = await self.parser.parse(query, target)
        t_parse = time.perf_counter()
        plan = self.domain.resolver.resolve(plan)
        ex = route(plan, self.domain.catalog)
        # Store clients are synchronous; keep them off the event loop.
        out = await run_in_threadpool(self.executor.run, ex, k, relax)
        timings = {
            "parse": round((t_parse - t0) * 1000, 1),
            **out.timings_ms,
            "total": round((time.perf_counter() - t0) * 1000, 1),
        }
        return SearchResponse(
            query=query,
            route=ex.route,
            plan=plan,
            results=out.results,
            notes=plan.notes + out.notes,
            timings_ms=timings,
        )
