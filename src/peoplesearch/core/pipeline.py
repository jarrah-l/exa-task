"""The search pipeline: parse → resolve → route → execute.

``SearchResponse`` keeps the plan, route and per-result evidence, which is what a future
answer-synthesis (RAG) stage needs: it can consume a response and cite the evidence it carries.
"""

from __future__ import annotations

import time
from contextlib import nullcontext
from dataclasses import replace
from functools import partial
from typing import Callable

from starlette.concurrency import run_in_threadpool

from . import trace
from .backends import Backends
from .domain import Domain
from .executor import Executor
from .interfaces import QueryParser, Scorer
from .results import RerankInfo, SearchResponse
from .routing import route
from .verify import Verifier, VerifyOptions

# Below this share of entities having a value, a strict filter on the field gets an explanatory note.
SPARSE_FIELD = 0.9


class SearchPipeline:
    def __init__(self, domain: Domain, parser: QueryParser, executor: Executor, backends: Backends = Backends(),
                 scorer_for: Callable[[str], Scorer] | None = None, verify: VerifyOptions = VerifyOptions(),
                 total_deadline_ms: float = 900):
        self.domain = domain
        self.parser = parser
        self.executor = executor
        self.backends = backends  # default for requests that don't choose their own
        self.scorer_for = scorer_for  # rerank model name -> scorer; None when no reranker is configured
        self.verify = verify  # default for requests that don't choose their own
        self.total_deadline_ms = total_deadline_ms  # request budget the verifier must fit in

    async def search(
        self, query: str, k: int = 25, target: str | None = None, backends: Backends | None = None,
        debug: bool = False, verify: VerifyOptions | None = None, deadline_ms: float | None = None,
    ) -> SearchResponse:
        """Run a search. ``debug=True`` also returns a trace of every intermediate step; ``verify`` overrides
        whether and how the verifier rescores the top candidates, ``deadline_ms`` the request's budget."""
        with trace.tracing() if debug else nullcontext() as collected:
            response = await self._search(query, k, target, backends or self.backends, verify or self.verify,
                                          deadline_ms or self.total_deadline_ms)
        if collected is not None:
            response.trace = collected.events
        return response

    def with_overrides(self, **changes) -> VerifyOptions:
        """The default verify options with the given (non-None) fields replaced, for a single request."""
        return replace(self.verify, **{k: v for k, v in changes.items() if v is not None})

    async def _search(self, query: str, k: int, target: str | None, backends: Backends, verify: VerifyOptions,
                      deadline_ms: float) -> SearchResponse:
        t0 = time.perf_counter()
        plan = await self.parser.parse(query, target)
        t_parse = time.perf_counter()
        plan = self.domain.resolver.resolve(plan)
        trace.record("resolve", plan=plan.model_dump(mode="json"))
        ex = route(plan, self.domain.catalog, backends)
        ex.notes.extend(self._coverage_notes(plan))
        trace.record("route", route=ex.route, execution_plan=ex.to_dict())
        notes: list[str] = []
        if verify.enabled and self.scorer_for is None:
            notes.append("verifier skipped: no reranker configured")
            verify = replace(verify, enabled=False)
        if verify.enabled and any(c.aggregate for c in plan.constraints):
            # The query asked for an order by a count ("most ..."); relevance must not override it.
            verify = replace(verify, enabled=False)
        # Store clients are synchronous; keep them off the event loop.
        if plan.limit:  # "top 5 ...": the query's own count wins over a larger default k
            k = min(k, plan.limit)
        retrieval = await run_in_threadpool(self.executor.retrieve, ex, k, verify.depth if verify.enabled else 0)
        rerank = None
        if verify.enabled and retrieval.fused:
            verifier = Verifier(self.scorer_for(verify.model), verify.depth, verify.weight, max_chars=verify.max_chars)
            remaining_ms = deadline_ms - (time.perf_counter() - t0) * 1000
            load_cards = partial(run_in_threadpool, self.domain.render_cards, ex.target)
            verified = await verifier.rerank(query, retrieval.fused, load_cards, remaining_ms)
            retrieval.fused = verified.fused
            notes.extend(verified.notes)
            rerank = RerankInfo(model=verify.model, depth=verify.depth, weight=verify.weight, docs=verified.docs,
                                cached_docs=verified.cached_docs, ms=verified.ms, cost_usd=verified.cost_usd,
                                fallback=verified.fallback)
        out = await run_in_threadpool(self.executor.finish, ex, retrieval, k)
        timings = {
            "parse": round((t_parse - t0) * 1000, 1),
            **out.timings_ms,
            **({"verify": rerank.ms} if rerank else {}),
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
            rerank=rerank,
        )

    def _coverage_notes(self, plan) -> list[str]:
        notes = []
        for c in plan.constraints:
            share = self.domain.field_coverage.get((plan.target, c.field))
            if c.required and not c.negate and share is not None and share < SPARSE_FIELD:
                notes.append(f"{c.field} is known for {share:.0%} of {plan.target} records; "
                             "those without a value were excluded.")
        return notes
