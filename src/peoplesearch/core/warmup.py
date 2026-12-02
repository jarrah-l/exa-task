"""Warm the graph database at startup by replaying past query plans.

A graph database plans and compiles each new statement text the first time it sees it, and right
after a restart its planner itself is cold: the first few multi-hop queries took 150-470 ms of
planning, against 2-8 ms once warm. Replaying the plans the LLM parser has already produced (its
persistent cache) runs those statement shapes once before users do. Only local steps run (name
resolution against the gazetteer, the graph query), so warming never calls a paid API.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Iterable

from .domain import Domain
from .parsing import validate_plan
from .plan import QueryPlan
from .routing import route

log = logging.getLogger(__name__)


def _prepare(plan: QueryPlan, domain: Domain) -> None:
    """Resolve names locally, innermost first; nested plans the graph can't compile into the outer
    query are executed separately at search time and arrive as ids, so they get an empty id list here."""
    for c in plan.constraints:
        if c.where is not None:
            _prepare(c.where, domain)
            inlines = getattr(domain.graph, "inlines", lambda _: False)
            if not inlines(c):
                c.resolved = []
    domain.resolver.resolve(plan)


def warm_graph(domain: Domain, raw_plans: Iterable[bytes], max_candidates: int,
               max_plans: int = 300, budget_s: float = 60.0) -> int:
    """Run the graph part of up to ``max_plans`` cached plans; returns how many ran."""
    start, ran = time.monotonic(), 0
    for blob in raw_plans:
        if ran >= max_plans or time.monotonic() - start > budget_s:
            break
        try:
            plan = validate_plan(json.loads(blob), "", domain, None, parser="warmup")
            _prepare(plan, domain)
            graph = route(plan, domain.catalog).graph
            if graph:
                domain.graph.find(plan.target, list(graph), max_candidates)
                ran += 1
        except Exception as e:  # a stale or odd cached plan must never stop the server
            log.debug("warmup skipped a plan: %r", e)
    log.info("graph warmup: ran %d cached plans in %.1fs", ran, time.monotonic() - start)
    return ran
