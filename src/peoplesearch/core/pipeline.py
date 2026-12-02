"""The search pipeline: parse → resolve → route → execute.

``SearchResponse`` keeps the plan, route and per-result evidence, which is what a future
answer-synthesis (RAG) stage needs: it can consume a response and cite the evidence it carries.
"""

from __future__ import annotations

import asyncio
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


VECTOR_TEXTS = ("plan", "query", "description")


def check_vector_text(value: str) -> str:
    if value not in VECTOR_TEXTS:
        raise ValueError(f"vector_text must be one of {VECTOR_TEXTS}, not {value!r}")
    return value


class SearchPipeline:
    def __init__(self, domain: Domain, parser: QueryParser, executor: Executor, backends: Backends = Backends(),
                 tags: TagResolver | None = None, verifier: Verifier | None = None,
                 verify_default: bool = False, total_deadline_ms: float = 1000, hints_default: bool = False,
                 synonyms: Synonyms | None = None, soft_tags: bool = False, vector_text: str = "plan",
                 speculative: bool = False):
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
        # What the vector half of text search embeds (lexical always uses the plan's text query):
        #   plan        the plan's text query (keyword-like residual)
        #   query       the raw query; its embedding is prefetched while the LLM parses, so it is fastest
        #   description the parser's semantic_text, a natural-language restatement of the whole query
        self.vector_text = check_vector_text(vector_text)
        # Latency switch: text search on the raw query (per possible target) starts with the request and
        # runs while the LLM parses; retrieval uses it unless the plan scopes text search further.
        self.speculative = speculative
        self.synonyms = synonyms or Synonyms()  # equivalent names supplied as data (renames, nicknames)

    async def search(
        self, query: str, k: int = 25, target: str | None = None, backends: Backends | None = None,
        debug: bool = False, verify: bool | None = None, hints: bool | None = None,
        vector_text: str | None = None,
    ) -> SearchResponse:
        """Run a search. ``debug=True`` also returns a trace of every intermediate step; ``verify``
        overrides whether the verifier rescores the top candidates, ``hints`` whether the parser is shown
        vocabulary values that contain words of the query."""
        with trace.tracing() if debug else nullcontext() as collected:
            response = await self._search(query, k, target, backends or self.backends, verify, hints,
                                          check_vector_text(vector_text or self.vector_text))
        if collected is not None:
            response.trace = collected.events
        return response

    async def _search(self, query: str, k: int, target: str | None, backends: Backends,
                      verify: bool | None, hints: bool | None, vector_text: str) -> SearchResponse:
        t0 = time.perf_counter()
        use_verifier = self.verify_default if verify is None else verify
        depth = max(k, self.verifier.depth if use_verifier and self.verifier else 0)
        speculation = None
        if self.speculative and backends.text_mode is not None:
            targets = [target] if target else list(self.domain.entities)
            speculation = asyncio.ensure_future(
                run_in_threadpool(self.executor.speculate, query, targets, depth, backends.text_mode))
        if vector_text == "query" and backends.text_mode in ("hybrid", "vector"):
            prefetch_query = getattr(self.domain.text, "prefetch", None)
            if prefetch_query:
                prefetch_query([query])
        use_hints = self.hints_default if hints is None else hints
        note = self.tags.hints(query, target) if use_hints and self.tags else None
        plan = await (self.parser.parse(query, target, hints=note) if note else self.parser.parse(query, target))
        t_parse = time.perf_counter()
        # Start embedding the plan's text query now, so it overlaps tag resolution (its own embedding
        # call) instead of following it: on a cold cache they were two serial ~400 ms calls.
        prefetch = getattr(self.domain.text, "prefetch", None) if vector_text != "query" else None
        text_query = route(plan, self.domain.catalog, backends).text_query if prefetch else None
        if text_query:
            prefetch([plan.semantic_text if vector_text == "description" and plan.semantic_text else text_query])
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
        if ex.text_query and vector_text == "query":
            ex.vector_text = query
        elif ex.text_query and vector_text == "description" and plan.semantic_text:
            ex.vector_text = plan.semantic_text
        ex.notes.extend(self._coverage_notes(plan))
        trace.record("route", route=ex.route, execution_plan=ex.to_dict())
        notes: list[str] = []
        if use_verifier and self.verifier is None:
            notes.append("verifier skipped: not configured")
            use_verifier = False
        depth = self.verifier.depth if use_verifier else 0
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
