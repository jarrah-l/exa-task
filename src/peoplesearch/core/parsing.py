"""Query understanding: a generic LLM parser and the speculative parser that races it against rules.

The LLM prompt is generated from the domain's field catalog, so the parser itself holds no
knowledge of the corpus. Output is validated against the catalog; anything invalid is dropped
rather than trusted.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from collections import OrderedDict
from typing import Any, Callable

from . import trace
from .catalog import FieldCatalog, FieldSpec
from .domain import Domain
from .interfaces import KeyValueCache, QueryParser
from .plan import Aggregate, Constraint, Op, QueryPlan, Temporal

log = logging.getLogger(__name__)


def render_prompt(domain: Domain) -> str:
    """System prompt describing the plan schema, built from the catalog and domain guidance."""
    lines = [
        "You convert search queries into a JSON query plan. Reply with JSON only.",
        "",
        'Schema: {"target": <entity type>, "constraints": [{"field", "op", "value", "temporal", '
        '"negate", "required", "aggregate"}], "text_query": <string or null>, "limit": <integer or null>}',
        "",
        "Entity types (target):",
    ]
    for e in domain.entities.values():
        lines.append(f"- {e.name}: {e.description}")
    lines += ["", "Fields (field: applies to | ops | description):"]
    for f in domain.catalog:
        extra = f" Allowed values: {', '.join(f.allowed_values)}." if f.allowed_values else ""
        temporal = " Supports temporal." if f.temporal else ""
        ex = f" Example value: {f.example}." if f.example else ""
        if f.countable:
            ex += f" Countable (scope {f.scope})."
        ops = "/".join(o.value for o in f.ops)
        lines.append(f"- {f.name}: {','.join(f.targets)} | {ops} | {f.description}{extra}{temporal}{ex}")
    lines += [
        "",
        "Ops: in = list of exact values/names; match = list of keywords or phrases (include synonyms); "
        "range = [min, max] with null for open ends; similar = {\"name\": ..., \"description\": ...}.",
        "temporal: current | past | former (used to, and no longer does) | any. Default any.",
        "required: true for things the user insists on; false for preferences.",
        "aggregate: \"count\" ranks results by how many of their related records (in that field's scope) "
        "satisfy the constraint, most first; it still requires at least one. Use it on a countable field when "
        "the user asks for the most / how many / ranking by number (\"companies that hired the most "
        "ex-Google engineers\", \"people who worked at the most FAANG companies\"); otherwise omit it.",
        "limit: the number of results the user asks for (\"top 5\"); otherwise null.",
        "text_query: whatever the user wants that no field captures (topics, skills, what they work on), "
        "phrased for semantic search. null if nothing is left.",
        "",
        domain.llm_guidance,
    ]
    for q, plan in domain.llm_examples:
        lines += ["", f"Query: {q}", f"Plan: {json.dumps(plan)}"]
    return "\n".join(lines)


def _coerce_value(op: Op, value: Any) -> Any:
    if op in (Op.IN, Op.MATCH):
        items = value if isinstance(value, list) else [value]
        return [str(v).strip() for v in items if v is not None and str(v).strip()]
    if op is Op.RANGE:
        if isinstance(value, dict):
            value = [value.get("min"), value.get("max")]
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError("range needs [min, max]")
        return [None if v is None else float(v) for v in value]
    if op is Op.SIMILAR:
        return value if isinstance(value, dict) else {"name": str(value)}
    return value


def _canonical_values(spec: FieldSpec, values: list[str]) -> tuple[list[str], list[str]]:
    """Map values onto the field's closed vocabulary (case-insensitive, then aliases)."""
    by_lower = {v.lower(): v for v in spec.allowed_values or ()}
    out, unknown = [], []
    for v in values:
        key = v.lower().strip()
        matches = (by_lower[key],) if key in by_lower else spec.value_aliases.get(key, ())
        if not matches:
            unknown.append(v)
        out.extend(m for m in matches if m not in out)
    return out, unknown


def _positive_int(value: Any) -> int | None:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def _aggregate(value: Any, spec: FieldSpec, negate: bool, plan: QueryPlan) -> Aggregate | None:
    """Keep an aggregate only where it means something: a countable, non-negated field, once per plan."""
    if not value:
        return None
    try:
        agg = Aggregate(str(value).lower())
    except ValueError:
        plan.notes.append(f"ignored unknown aggregate {value!r}")
        return None
    if not spec.countable or negate:
        plan.notes.append(f"{spec.name} cannot be ranked by {agg.value}; ignored")
        return None
    if any(c.aggregate for c in plan.constraints):
        plan.notes.append(f"only one constraint can be ranked by {agg.value}; ignored it on {spec.name}")
        return None
    return agg


def validate_plan(raw: dict[str, Any], query: str, domain: Domain, target: str | None, parser: str) -> QueryPlan:
    """Build a ``QueryPlan`` from untrusted JSON, keeping only what the catalog allows."""
    catalog: FieldCatalog = domain.catalog
    tgt = target or raw.get("target")
    if tgt not in domain.entities:
        tgt = domain.default_target
    plan = QueryPlan(query=query, target=tgt, parser=parser, text_query=raw.get("text_query") or None,
                     limit=_positive_int(raw.get("limit")))
    for c in raw.get("constraints") or []:
        try:
            spec = catalog.get(c["field"])
            if spec is None or tgt not in spec.targets:
                plan.notes.append(f"parser produced unsupported field {c.get('field')!r}; ignored")
                continue
            op = Op(c.get("op") or spec.ops[0])
            if op not in spec.ops:
                op = spec.ops[0]
            temporal = Temporal(c.get("temporal") or "any") if spec.temporal else Temporal.ANY
            value = _coerce_value(op, c.get("value"))
            if spec.allowed_values and isinstance(value, list):
                value, unknown = _canonical_values(spec, value)
                if unknown:
                    plan.notes.append(f"ignored unknown {spec.name} values {unknown}")
            if value in ([], None, {}):
                continue
            negate, required = bool(c.get("negate", False)), bool(c.get("required", True))
            aggregate = _aggregate(c.get("aggregate"), spec, negate, plan)
            plan.constraints.append(
                Constraint(
                    field=spec.name, op=op, value=value, temporal=temporal, negate=negate,
                    # Counting what the user ranks by implies at least one must match.
                    required=required or aggregate is not None, aggregate=aggregate,
                )
            )
        except (KeyError, ValueError, TypeError) as e:
            plan.notes.append(f"dropped malformed constraint {c!r}: {e}")
    return plan


class LLMParser:
    """Parses with any OpenAI-compatible chat endpoint (OpenRouter, OpenAI, a local server...)."""

    name = "llm"

    def __init__(self, domain: Domain, client, model: str, extra_body: dict | None = None, cache_size: int = 2048,
                 disk_cache: KeyValueCache | None = None):
        self.domain = domain
        self.client = client  # an openai.AsyncOpenAI
        self.model = model
        self.extra_body = extra_body or {}
        self.system_prompt = render_prompt(domain)
        self._cache: OrderedDict[tuple[str, str | None], QueryPlan] = OrderedDict()
        self._cache_size = cache_size
        # Raw LLM replies persisted across restarts. The key covers model, prompt and settings, so
        # editing the prompt or catalog is just a miss; replies are re-validated on every use.
        self._disk = disk_cache

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        key = (" ".join(query.lower().split()), target)
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key].model_copy(deep=True)
        user = query if not target else f"{query}\n(target is fixed: {target})"
        disk_key = hashlib.sha256("\x1f".join(
            [self.model, json.dumps(self.extra_body, sort_keys=True), self.system_prompt, user]).encode()).hexdigest()
        cached = self._disk.get(disk_key) if self._disk is not None else None
        if cached is not None:
            content = cached.decode("utf-8")
        else:
            resp = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": self.system_prompt}, {"role": "user", "content": user}],
                response_format={"type": "json_object"},  # json_schema support varies across providers
                temperature=0,
                max_tokens=600,
                extra_body=self.extra_body,
            )
            content = resp.choices[0].message.content or "{}"
        raw = json.loads(content)
        if cached is None and self._disk is not None:
            self._disk.put(disk_key, content.encode("utf-8"))  # only after it parsed as JSON
        plan = validate_plan(raw, query, self.domain, target, parser=self.name)
        self._cache[key] = plan
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return plan.model_copy(deep=True)


class SpeculativeParser:
    """Runs the rule parser and the LLM parser together; uses the LLM plan if it lands in time.

    The rule plan is always available within milliseconds, which bounds latency. A late LLM call is
    *not* cancelled: it finishes in the background and fills the LLM cache, so a repeated query gets
    the better plan.
    """

    name = "speculative"

    def __init__(self, fast: QueryParser, slow: QueryParser | None, deadline_ms: int,
                 on_fast_plan: Callable[[QueryPlan], None] | None = None):
        self.fast = fast
        self.slow = slow
        self.deadline = deadline_ms / 1000
        # Called with the rule plan while the LLM is still thinking, e.g. to start embedding its text
        # query. The LLM plan usually asks for the same text, so its search then finds it ready.
        self.on_fast_plan = on_fast_plan
        self._background: set[asyncio.Task] = set()

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        if self.slow is None:
            plan = await self.fast.parse(query, target)
            trace.record("parse.rules", plan=plan.model_dump(mode="json"))
            trace.record("parse.llm", status="disabled")
            return plan
        t0 = time.perf_counter()
        slow_task = asyncio.create_task(self.slow.parse(query, target))
        fast_plan = await self.fast.parse(query, target)
        trace.record("parse.rules", plan=fast_plan.model_dump(mode="json"),
                     ms=round((time.perf_counter() - t0) * 1000, 1))
        if self.on_fast_plan:
            self.on_fast_plan(fast_plan)
        done, _ = await asyncio.wait({slow_task}, timeout=self.deadline)
        llm_ms = round((time.perf_counter() - t0) * 1000, 1)
        if slow_task in done and slow_task.exception() is None:
            plan = slow_task.result()
            trace.record("parse.llm", status="used", plan=plan.model_dump(mode="json"), ms=llm_ms)
            return plan
        if slow_task in done:
            log.warning("LLM parse failed: %s", slow_task.exception())
            trace.record("parse.llm", status="failed", error=repr(slow_task.exception()), ms=llm_ms)
            fast_plan.notes.append("LLM parser failed; used rule-based plan")
        else:
            trace.record("parse.llm", status="missed deadline", ms=llm_ms,
                         hint="still running in the background; repeat the query to get its (cached) plan")
            self._background.add(slow_task)
            slow_task.add_done_callback(self._background.discard)
            slow_task.add_done_callback(lambda t: t.cancelled() or t.exception())  # silence warnings
            fast_plan.notes.append(f"LLM parser missed the {int(self.deadline * 1000)} ms deadline; used rule-based plan")
        return fast_plan
