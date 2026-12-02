"""Query understanding: a generic LLM parser and the speculative parser that races it against a fast fallback.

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
from .catalog import FieldCatalog, FieldKind, FieldSpec
from .domain import Domain
from .interfaces import KeyValueCache, QueryParser
from .plan import Aggregate, Constraint, Op, QueryPlan, Temporal

log = logging.getLogger(__name__)


# What the model is told per field kind. Resolution against the data is chosen by kind, so the
# prompt explains kinds once instead of explaining fields one by one. Domains can append a note per
# kind (``Domain.llm_kind_notes``), e.g. with examples from their own data.
KIND_INSTRUCTIONS: dict[FieldKind, str] = {
    FieldKind.ENTITY: "Names as the user writes them; they are looked up in the data. Also list well-known "
                      "former or alternate names of the same thing.",
    FieldKind.CLOSED: "Pick only from the listed values (count = records having it), and only when the query "
                      "clearly states one. Otherwise leave the field out.",
    FieldKind.TAGS: "Give one or more short descriptive phrases for the category, spelling out abbreviations "
                    "and leaving out nouns that only name the entity type; one phrase per concept.",
    FieldKind.NUMBER: "Ranges as bounds: gt / gte for the low end, lt / lte for the high end, leaving out an open "
                      "end. Vague words become soft ranges (required=false) based on the data's spread where shown.",
    FieldKind.PLACE: "Places as the user wrote them.",
    FieldKind.TEXT: "The user's own phrase, not a list of synonyms.",
    FieldKind.EXEMPLAR: "An example the user names: its name and a one-line description of what it is.",
}

RULES = """\
Rules:
- target is the entity type the user wants listed.
- required=true only for what the user explicitly states and the data can check. Vague qualifiers are soft (required=false).
- Never invent constraints, and never emit a closed value the query does not clearly state. A word naming a group of closed values is the set of values it covers. A closed value inferred rather than named is required=false.
- Prefer a field over text_query when one fits; text_query holds only what no field captures, phrased for semantic search (null if nothing is left).
- temporal: current | past | former (held before, and no longer) | any. A time-scoped fact is current unless the query places it elsewhere, and a time word applies only to the facts it modifies.
- aggregate: "count" on a countable field ranks results by how many of their related records satisfy it, most first (still requiring at least one). Use it only when the user asks for the most / how many / a ranking by number; otherwise omit it.
- Range bounds follow the words: a bound the query excludes ("after", "over", "more than", "under", "before") is gt / lt; one it includes ("since", "from", "at least", "or more", "up to", "in") is gte / lte.
- limit: the number of results the user asks for ("top 5"); otherwise null.
- A related entity described rather than named is op "where" on a field linking to its type: the value is its own plan with that type's fields, nested as deep as the query goes. Prefer a direct field when one says it."""


def closed_values(spec: FieldSpec, domain: Domain) -> list[str] | None:
    """Allowed values of a closed field: the data's own (from field_stats.json) when known, else the catalog's."""
    counts = (getattr(domain, "field_stats", None) or {}).get(spec.name, {}).get("values")
    if counts:
        return sorted(counts, key=lambda v: -counts[v])
    return list(spec.allowed_values) if spec.allowed_values else None


def _field_line(f: FieldSpec, domain: Domain) -> str:
    stats = (getattr(domain, "field_stats", None) or {}).get(f.name, {})
    ops = "/".join(o.value for o in f.accepts)
    line = f"- {f.name} ({f.kind.value}; {ops}{'; temporal' if f.temporal else ''}): {f.description}."
    if f.kind is FieldKind.CLOSED:
        counts = stats.get("values") or {}
        values = closed_values(f, domain) or []
        line += " Values: " + ", ".join(f"{v} ({counts[v]})" if v in counts else v for v in values) + "."
    elif f.kind is FieldKind.NUMBER and "p50" in stats:
        line += " Data: " + ", ".join(f"p{p} {stats[f'p{p}']:g}" for p in (10, 50, 90) if f"p{p}" in stats)
    elif f.example:
        line += f" Example: {f.example}"
    if f.links:
        line += f" Links {f.links}."
    if f.countable:
        line += " Countable."
    return line


def render_prompt(domain: Domain) -> str:
    """System prompt describing the plan schema, built from the catalog (grouped by field kind) and guidance."""
    lines = [
        "You convert search queries into a JSON query plan. Reply with JSON only.",
        "",
        'Schema: {"target": <entity type>, "constraints": [{"field", "op", "value", "temporal", '
        '"negate", "required", "aggregate"}], "text_query": <string or null>, "limit": <integer or null>}',
        "Ops: in = exact values/names; match = phrases; range = {\"gt\"|\"gte\": low, \"lt\"|\"lte\": high}; similar = {\"name\", \"description\"}; "
        'where = {"constraints": [...], "text_query": ...}, a nested plan over the linked entity type.',
        "",
        "Entity types (target):",
    ]
    lines += [f"- {e.name}: {e.description}" for e in domain.entities.values()]
    notes = getattr(domain, "llm_kind_notes", None) or {}
    lines += ["", "Field kinds:"]
    lines += [f"- {k.value}: {KIND_INSTRUCTIONS[k]}" + (f" {notes[k.value]}" if k.value in notes else "")
              for k in FieldKind]
    # Fields are listed under the target they constrain: with all targets' fields interleaved, the
    # model borrowed one target's fields for queries about another.
    for name in domain.entities:
        specs = domain.catalog.for_target(name)
        if specs:
            lines += ["", f"Fields when target is {name}:"]
            lines += [_field_line(f, domain) for f in sorted(specs, key=lambda f: list(FieldKind).index(f.kind))]
    lines += ["", RULES]
    if domain.llm_guidance:
        lines += ["", domain.llm_guidance.strip()]
    for q, plan in domain.llm_examples:
        lines += ["", f"Query: {q}", f"Plan: {json.dumps(plan, separators=(',', ':'))}"]
    return "\n".join(lines)


def _coerce_value(op: Op, value: Any) -> Any:
    if op in (Op.IN, Op.MATCH):
        items = value if isinstance(value, list) else [value]
        return [str(v).strip() for v in items if v is not None and str(v).strip()]
    if op is Op.RANGE:
        return _range(value)[0]
    if op is Op.SIMILAR:
        return value if isinstance(value, dict) else {"name": str(value)}
    return value


def _range(value: Any) -> tuple[list[float | None], tuple[bool, bool]]:
    """A range as ([min, max], (min excluded, max excluded)), from bounds {"gt"|"gte", "lt"|"lte"},
    {"min", "max"} or [min, max] (the last two inclusive)."""
    if isinstance(value, dict):
        lo_key = next((k for k in ("gt", "gte", "min") if value.get(k) is not None), None)
        hi_key = next((k for k in ("lt", "lte", "max") if value.get(k) is not None), None)
        bounds = [value.get(lo_key) if lo_key else None, value.get(hi_key) if hi_key else None]
        exclusive = (lo_key == "gt", hi_key == "lt")
    elif isinstance(value, list) and len(value) == 2:
        bounds, exclusive = value, (False, False)
    else:
        raise ValueError("range needs bounds")
    return [None if v is None else float(v) for v in bounds], exclusive


def _canonical_values(allowed: list[str], values: list[str]) -> tuple[list[str], list[str]]:
    """Map values onto the closed vocabulary, ignoring case. Returns (known, unknown)."""
    by_lower = {v.lower(): v for v in allowed}
    known, unknown = [], []
    for v in values:
        match = by_lower.get(v.lower().strip())
        if match is None:
            unknown.append(v)
        elif match not in known:
            known.append(match)
    return known, unknown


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


def _for_target(spec: FieldSpec | None, target: str, catalog: FieldCatalog, plan: QueryPlan) -> FieldSpec | None:
    """The field to use on ``target``. A field of another target is swapped for the one field of this target
    that resolves against the same value vocabulary (the related record's version of the same attribute);
    otherwise there is no such field."""
    if spec is None or target in spec.targets:
        return spec
    twins = [f for f in catalog.for_target(target) if spec.vocab and f.vocab == spec.vocab and f.kind is spec.kind]
    if len(twins) != 1:
        return None
    plan.notes.append(f"parser used {spec.name!r} on a {target}; read it as {twins[0].name!r}")
    return twins[0]


# Deepest nesting of "where" plans kept; anything deeper is dropped with a note.
MAX_NESTING = 3


def validate_plan(raw: dict[str, Any], query: str, domain: Domain, target: str | None, parser: str,
                  depth: int = 0) -> QueryPlan:
    """Build a ``QueryPlan`` from untrusted JSON, keeping only what the catalog allows.

    A "where" constraint's value is validated the same way, as a plan for the field's linked entity type."""
    catalog: FieldCatalog = domain.catalog
    tgt = target or raw.get("target")
    if tgt not in domain.entities:
        tgt = domain.default_target
    plan = QueryPlan(query=query, target=tgt, parser=parser, text_query=raw.get("text_query") or None,
                     limit=_positive_int(raw.get("limit")))
    for c in raw.get("constraints") or []:
        try:
            spec = _for_target(catalog.get(c["field"]), tgt, catalog, plan)
            if spec is None:
                plan.notes.append(f"parser produced unsupported field {c.get('field')!r}; ignored")
                continue
            op = Op(c.get("op") or spec.ops[0])
            if op not in spec.accepts:
                op = spec.ops[0]
            temporal = Temporal(c.get("temporal") or "any") if spec.temporal else Temporal.ANY
            if op is Op.WHERE:
                sub = _nested(c.get("value"), spec, query, domain, parser, depth, plan)
                if sub is None:
                    continue
                plan.constraints.append(Constraint(
                    field=spec.name, op=op, value=[], where=sub, temporal=temporal,
                    negate=bool(c.get("negate", False)), required=bool(c.get("required", True)),
                    aggregate=_aggregate(c.get("aggregate"), spec, bool(c.get("negate", False)), plan)))
                continue
            value = _coerce_value(op, c.get("value"))
            allowed = closed_values(spec, domain) if spec.kind is FieldKind.CLOSED else None
            if allowed and isinstance(value, list):
                value, unknown = _canonical_values(allowed, value)
                if unknown:
                    plan.notes.append(f"ignored unknown {spec.name} values {unknown}")
            if value in ([], None, {}):
                continue
            # Closed values are the data's own classification of records, and the mapping from the user's
            # words to them is lossy, so unless the parser marks one required it only ranks.
            negate = bool(c.get("negate", False))
            required = bool(c.get("required", spec.kind is not FieldKind.CLOSED))
            aggregate = _aggregate(c.get("aggregate"), spec, negate, plan)
            plan.constraints.append(
                Constraint(
                    field=spec.name, op=op, value=value, temporal=temporal, negate=negate,
                    exclusive=_range(c.get("value"))[1] if op is Op.RANGE else (False, False),
                    # Counting what the user ranks by implies at least one must match.
                    required=required or aggregate is not None, aggregate=aggregate,
                )
            )
        except (KeyError, ValueError, TypeError) as e:
            plan.notes.append(f"dropped malformed constraint {c!r}: {e}")
    return plan


def _nested(value: Any, spec: FieldSpec, query: str, domain: Domain, parser: str, depth: int,
            plan: QueryPlan) -> QueryPlan | None:
    """The validated sub-plan of a "where" constraint, or None (with a note) if it is unusable."""
    if depth + 1 > MAX_NESTING:
        plan.notes.append(f"dropped {spec.name} nested deeper than {MAX_NESTING} levels")
        return None
    if not isinstance(value, dict):
        raise ValueError("where needs a nested plan object")
    sub = validate_plan(value, query, domain, spec.links, parser, depth + 1)
    plan.notes.extend(f"{spec.name}: {n}" for n in sub.notes)
    sub.notes = []
    if not sub.constraints and not sub.text_query:
        plan.notes.append(f"dropped empty nested plan on {spec.name}")
        return None
    return sub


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
        self._cache: OrderedDict[tuple[str, str | None, str | None], QueryPlan] = OrderedDict()
        self._cache_size = cache_size
        # Raw LLM replies persisted across restarts. The key covers model, prompt and settings, so
        # editing the prompt or catalog is just a miss; replies are re-validated on every use.
        self._disk = disk_cache

    async def parse(self, query: str, target: str | None = None, hints: str | None = None) -> QueryPlan:
        key = (" ".join(query.lower().split()), target, hints)
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key].model_copy(deep=True)
        user = query if not target else f"{query}\n(target is fixed: {target})"
        if hints:
            user = f"{user}\n\n{hints}"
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
                # Reasoning tokens count against this limit on OpenRouter; 600 truncated some replies
                # mid-JSON, and a truncated reply is neither used nor cached.
                max_tokens=1500,
                extra_body=self.extra_body,
            )
            content = resp.choices[0].message.content or "{}"
            # OpenRouter says which host served the call; it is the main source of parse-latency variance.
            trace.record("parse.provider", provider=getattr(resp, "provider", None), model=getattr(resp, "model", None))
        raw = json.loads(content)
        if cached is None and self._disk is not None:
            self._disk.put(disk_key, content.encode("utf-8"))  # only after it parsed as JSON
        plan = validate_plan(raw, query, self.domain, target, parser=self.name)
        self._cache[key] = plan
        if len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return plan.model_copy(deep=True)


def _log_late_failure(task: asyncio.Task) -> None:
    """A late LLM parse fills the plan cache when it succeeds; say so when it doesn't, since the next
    identical query would otherwise silently pay for (and miss) the LLM again."""
    if not task.cancelled() and task.exception() is not None:
        log.warning("late LLM parse failed, so its plan was not cached: %r", task.exception())


class RawQueryParser:
    """The plan used when the LLM parser is unavailable, fails or is late: no constraints, the whole query
    as text. Nothing is interpreted, so nothing can be misread; hybrid search and the verifier do the rest."""

    name = "raw"

    def __init__(self, default_target: str):
        self.default_target = default_target

    async def parse(self, query: str, target: str | None = None) -> QueryPlan:
        return QueryPlan(query=query, target=target or self.default_target, parser=self.name,
                         text_query=query.strip() or None)


class SpeculativeParser:
    """Runs the fallback parser and the LLM parser together; uses the LLM plan if it lands in time.

    The fallback plan is always available at once, which bounds latency. A late LLM call is
    *not* cancelled: it finishes in the background and fills the LLM cache, so a repeated query gets
    the better plan.
    """

    name = "speculative"

    def __init__(self, fast: QueryParser, slow: QueryParser | None, deadline_ms: int,
                 on_fast_plan: Callable[[QueryPlan], None] | None = None,
                 choose_target: Callable[[str], str | None] | None = None):
        self.fast = fast
        self.slow = slow
        self.deadline = deadline_ms / 1000
        # Called with the fallback plan while the LLM is still thinking, e.g. to start embedding its text
        # query. The LLM plan usually asks for the same text, so its search then finds it ready.
        self.on_fast_plan = on_fast_plan
        self._background: set[asyncio.Task] = set()
        # When the fallback plan is used and the caller fixed no target, this picks one (e.g.
        # core.target.TargetChooser); the fallback parser alone can only assume the default type.
        self.choose_target = choose_target

    async def parse(self, query: str, target: str | None = None, hints: str | None = None) -> QueryPlan:
        if self.slow is None:
            plan = await self.fast.parse(query, target)
            trace.record("parse.fallback", plan=plan.model_dump(mode="json"))
            trace.record("parse.llm", status="disabled")
            return plan
        t0 = time.perf_counter()
        slow_call = self.slow.parse(query, target, hints=hints) if hints else self.slow.parse(query, target)
        slow_task = asyncio.create_task(slow_call)
        fast_plan = await self.fast.parse(query, target)
        trace.record("parse.fallback", plan=fast_plan.model_dump(mode="json"),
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
            fast_plan.notes.append("LLM parser failed; searched the whole query as text")
        else:
            trace.record("parse.llm", status="missed deadline", ms=llm_ms,
                         hint="still running in the background; repeat the query to get its (cached) plan")
            self._background.add(slow_task)
            slow_task.add_done_callback(self._background.discard)
            slow_task.add_done_callback(_log_late_failure)
            fast_plan.notes.append(f"LLM parser missed the {int(self.deadline * 1000)} ms deadline; searched the whole query as text")
        return await self._retarget(fast_plan, query, target)

    async def _retarget(self, plan: QueryPlan, query: str, target: str | None) -> QueryPlan:
        if target is not None or self.choose_target is None:
            return plan
        try:
            chosen = await asyncio.to_thread(self.choose_target, query)
        except Exception as e:  # noqa: BLE001 - a failed guess keeps the default type
            log.warning("target choice failed: %s", e)
            return plan
        if not chosen or chosen == plan.target:
            return plan
        retargeted = await self.fast.parse(query, chosen)
        retargeted.notes = plan.notes + [f"target {chosen} chosen by similarity to the entity descriptions"]
        return retargeted
