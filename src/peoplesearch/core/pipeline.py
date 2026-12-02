"""The search pipeline: parse → resolve → route → execute.

``SearchResponse`` keeps the plan, route and per-result evidence, which is what a future
answer-synthesis (RAG) stage needs: it can consume a response and cite the evidence it carries.
"""

from __future__ import annotations

import asyncio
import logging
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
from .plan import Constraint, QueryPlan
from .resolution import TagResolver
from .results import RerankInfo, SearchResponse
from .routing import route
from .synonyms import Synonyms
from .verify import RerankOverrides, Verifier, needs_verification

log = logging.getLogger(__name__)

# Below this share of entities having a value, a strict filter on the field gets an explanatory note.
SPARSE_FIELD = 0.9
# Most ids a nested plan passes up when it has a text part: semantic matches past this depth are mostly
# noise, while a purely structural nested plan passes up everything the graph returns.
NESTED_TEXT_LIMIT = 200


class SearchPipeline:
    def __init__(self, domain: Domain, parser: QueryParser, executor: Executor, backends: Backends = Backends(),
                 tags: TagResolver | None = None, verifier: Verifier | None = None,
                 verify_default: bool = False, total_deadline_ms: float = 1000, hints_default: bool = False,
                 synonyms: Synonyms | None = None, vector_from_query: bool = False,
                 speculative: bool = False, scorer_for: Callable[[str], Scorer] | None = None,
                 concept_text_mode: str | None = None, verify_min_ms: float = 0.0):
        self.domain = domain
        self.parser = parser
        self.executor = executor
        self.tags = tags  # resolves TAGS constraints against corpus vocabularies
        self.backends = backends  # default for requests that don't choose their own
        self.verifier = verifier
        # Rerank model name -> scorer, so a request can choose another model than the verifier's own.
        self.scorer_for = scorer_for
        self.verify_default = verify_default  # whether requests that don't choose verify
        self.total_deadline_ms = total_deadline_ms  # request budget the verifier must fit in
        self.verify_min_ms = verify_min_ms  # time the verifier always gets, even past that budget
        self.hints_default = hints_default  # whether the parser is shown matching vocabulary values
        # Latency switch: the vector half of text search embeds the raw query, which is prefetched while
        # the LLM parses, instead of the plan's text query, which can only be embedded after it.
        self.vector_from_query = vector_from_query
        # Experiment: text search mode for text queries made only of parser-normalised concepts. Keyword
        # matching on a concept stems "developer" into "Business Development"; meaning should decide.
        self.concept_text_mode = concept_text_mode
        # Latency switch: text search on the raw query (per possible target) starts with the request and
        # runs while the LLM parses; retrieval uses it unless the plan scopes text search further.
        self.speculative = speculative
        self.synonyms = synonyms or Synonyms()  # equivalent names supplied as data (renames, nicknames)

    async def warm_up(self) -> None:
        """Pay the one-off costs before the first user query does: loading the value vocabularies
        (hundreds of MB of vectors), and opening the store and API connections with a real search."""
        for vocab in self.domain.vocabs.values():
            await run_in_threadpool(lambda v=vocab: v.available)
        try:
            for target in self.domain.entities:
                await self.search("warm up", k=1, target=target, verify=False)
        except Exception as e:  # noqa: BLE001 - a failed warm-up only means a slower first query
            log.warning("warm-up search failed: %s", e)

    async def search(
        self, query: str, k: int = 25, target: str | None = None, backends: Backends | None = None,
        debug: bool = False, verify: bool | None = None, hints: bool | None = None,
        rerank: RerankOverrides | None = None, deadline_ms: float | None = None,
    ) -> SearchResponse:
        """Run a search. ``debug=True`` also returns a trace of every intermediate step; ``verify``
        overrides whether the verifier rescores the top candidates, ``hints`` whether the parser is shown
        vocabulary values that contain words of the query. ``rerank`` changes the verifier's model, depth,
        weight or card length for this request (and turns it on unless ``verify`` is False);
        ``deadline_ms`` replaces the request's latency budget."""
        with trace.tracing() if debug else nullcontext() as collected:
            response = await self._search(query, k, target, backends or self.backends, verify, hints, rerank,
                                          deadline_ms or self.total_deadline_ms)
        if collected is not None:
            response.trace = collected.events
        return response

    async def _search(self, query: str, k: int, target: str | None, backends: Backends,
                      verify: bool | None, hints: bool | None, rerank: RerankOverrides | None,
                      deadline_ms: float) -> SearchResponse:
        t0 = time.perf_counter()
        use_verifier = (self.verify_default or rerank is not None) if verify is None else verify
        verifier = self._verifier_for(rerank) if use_verifier else None
        depth = max(k, verifier.depth if verifier else 0)
        speculation = None
        if self.speculative and backends.text_mode is not None:
            targets = [target] if target else list(self.domain.entities)
            speculation = asyncio.ensure_future(
                run_in_threadpool(self.executor.speculate, query, targets, depth, backends.text_mode))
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
        nested_ms: list[float] = []
        plan = await self._resolve(plan, backends, nested_ms)
        t_resolve = time.perf_counter()
        trace.record("resolve", plan=plan.model_dump(mode="json"))
        ex = route(plan, self.domain.catalog, backends)
        if self.vector_from_query and ex.text_query:
            ex.vector_text = query
        if self.concept_text_mode and ex.text_query and not ex.text_is_free and ex.text_mode == "hybrid":
            ex.text_mode = self.concept_text_mode
        ex.notes.extend(self._coverage_notes(plan))
        trace.record("route", route=ex.route, execution_plan=ex.to_dict())
        notes: list[str] = []
        if use_verifier and verifier is None:
            notes.append("verifier skipped: not configured")
            use_verifier = False
        if use_verifier and any(c.aggregate for c in plan.constraints):
            # The query asked for an order by a count ("most ..."); relevance must not override it.
            use_verifier = False
        # An explicit rerank request is honoured even for exact-lookup queries the default rule skips.
        if use_verifier and rerank is None and not needs_verification(ex, self.domain.catalog):
            use_verifier = False
        depth = verifier.depth if use_verifier else 0
        # Store clients are synchronous; keep them off the event loop.
        if plan.limit:  # "top 5 ...": the query's own count wins over a larger default k
            k = min(k, plan.limit)
        pool = None
        if speculation is not None:
            try:
                pool = (await speculation).get(ex.target)
            except Exception as e:  # noqa: BLE001 - speculation is an optimisation; search without it
                notes.append(f"speculative text search failed: {type(e).__name__}")
        retrieve = partial(self.executor.retrieve, pool=pool) if pool is not None else self.executor.retrieve
        retrieval = await run_in_threadpool(retrieve, ex, k, depth)
        info = None
        if use_verifier and retrieval.fused:
            # The verifier gets what is left of the budget, but never less than verify_min_ms: a skipped
            # verifier ships the unchecked fused order, which costs more than a slightly late answer.
            remaining_ms = max(deadline_ms - (time.perf_counter() - t0) * 1000, self.verify_min_ms)
            load_cards = partial(run_in_threadpool, self.domain.render_cards, ex.target)
            verified = await verifier.rerank(query, retrieval.fused, load_cards, remaining_ms)
            retrieval.fused = verified.fused
            notes.extend(verified.notes)
            info = RerankInfo(model=verifier.model, depth=verifier.depth, weight=verifier.weight, docs=verified.docs,
                              cached_docs=verified.cached_docs, ms=verified.ms, cost_usd=verified.cost_usd,
                              fallback=verified.fallback)
        out = await run_in_threadpool(self.executor.finish, ex, retrieval, k)
        timings = {
            "parse": round((t_parse - t0) * 1000, 1),
            "resolve": round((t_resolve - t_parse) * 1000, 1),
            **({"nested": round(sum(nested_ms), 1), "nested_queries": len(nested_ms)} if nested_ms else {}),
            **out.timings_ms,
            **({"verify": info.ms} if info else {}),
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
            rerank=info,
        )

    def _verifier_for(self, rerank: RerankOverrides | None) -> Verifier | None:
        """The server's verifier, or a copy with this request's overrides (another model needs ``scorer_for``)."""
        base = self.verifier
        if rerank is None or base is None:
            return base
        scorer = base.scorer
        if rerank.model and rerank.model != base.model:
            if self.scorer_for is None:
                return None
            scorer = self.scorer_for(rerank.model)
        return Verifier(scorer, rerank.depth or base.depth,
                        base.weight if rerank.weight is None else rerank.weight,
                        base.margin_ms, base.min_budget_ms, model=rerank.model or base.model,
                        max_chars=rerank.max_chars or base.max_chars)

    async def _resolve(self, plan: QueryPlan, backends: Backends, nested_ms: list[float] | None = None) -> QueryPlan:
        """Attach data values and ids to the plan's constraints; nested ("where") plans are resolved and
        executed first, innermost first, and their result ids become the linking constraint's ``resolved``."""
        for c in plan.constraints:
            if c.where is not None:
                c.where = await self._resolve(c.where, backends, nested_ms)
                if backends.graph and getattr(self.domain.graph, "inlines", lambda _: False)(c):
                    # Purely structural: the graph compiles it into the outer query (one statement).
                    trace.record("nested", field=c.field, target=c.where.target, inline=True)
                    continue
                t = time.perf_counter()
                c.resolved = await self._run_nested(c, backends)
                if nested_ms is not None:
                    nested_ms.append(round((time.perf_counter() - t) * 1000, 1))
        plan = self.domain.resolver.resolve(self.synonyms.expand(plan))
        if self.tags:
            plan = await run_in_threadpool(self.tags.resolve, plan)
        return plan

    async def _run_nested(self, c: Constraint, backends: Backends) -> list[str] | None:
        """Ids of the entities satisfying ``c.where`` (a resolved plan), for the outer graph query;
        None when every nested fact is checked on the linking record instead."""
        sub = c.where
        # Facts the graph checks on the linking record itself (e.g. a role held at the outer entity)
        # are left out here; they don't describe the nested entity on its own.
        bound = getattr(self.domain.graph, "bound_on_link", lambda _: [])(c)
        if bound:
            sub = sub.with_constraints([x for x in sub.constraints if not any(x is b for b in bound)])
            if not sub.constraints and not sub.text_query:
                trace.record("nested", field=c.field, target=sub.target, total=None, note="checked on the link only")
                return None  # no condition on the nested entity beyond the linking record
        ex = route(sub, self.domain.catalog, backends)
        limit = NESTED_TEXT_LIMIT if ex.text_query else self.executor.max_graph_candidates
        retrieval = await run_in_threadpool(self.executor.retrieve, ex, limit)
        ids = [f.id for f in retrieval.fused]
        trace.record("nested", field=c.field, target=sub.target, plan=sub.model_dump(mode="json"),
                     route=ex.route, total=len(ids), ids=ids[:20])
        return ids

    def _coverage_notes(self, plan) -> list[str]:
        notes = []
        for c in plan.constraints:
            share = self.domain.field_coverage.get((plan.target, c.field))
            if c.required and not c.negate and share is not None and share < SPARSE_FIELD:
                notes.append(f"{c.field} is known for {share:.0%} of {plan.target} records; "
                             "those without a value were excluded.")
        return notes
