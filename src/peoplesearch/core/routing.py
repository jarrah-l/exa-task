"""Routing: split a resolved ``QueryPlan`` into per-backend work.

Routing is a pure function of the plan and the field catalog, so it is cheap, deterministic and
testable. The route label (e.g. ``expand→graph→text``) is returned to callers for explainability.

When a backend is switched off (see ``core.backends``), routing degrades rather than fails: graph
fields are searched as text, and with no text search left, only the graph constraints run.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields

from .backends import Backends
from .catalog import Backend, FieldCatalog
from .plan import Constraint, Op, QueryPlan


@dataclass
class ExecutionPlan:
    target: str
    expansions: list[Constraint] = field(default_factory=list)
    graph: list[Constraint] = field(default_factory=list)
    text_query: str | None = None
    text_mode: str | None = "hybrid"  # hybrid | vector | lexical; None when text search is disabled
    # When the text query carries a time-scoped phrase ("current ..."), restrict text matching to chunks
    # from that time, so a past record can't satisfy a current intent.
    text_temporal: str | None = None
    # Text whose embedding drives the vector half of text search, when it should differ from
    # text_query (e.g. the raw query, whose embedding was started before the parse finished).
    vector_text: str | None = None
    # True when the text query holds words the user typed as free text (names, keywords, the raw query);
    # False when it is made only of constraint values the parser normalised into concepts ("developer").
    text_is_free: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def route(self) -> str:
        stages = []
        if self.expansions:
            stages.append("expand")
        if self.graph or self.expansions:
            stages.append("graph")
        if self.text_query:
            stages.append("text" if self.text_mode == "hybrid" else f"text({self.text_mode})")
        return "→".join(stages) or "empty"

    def to_dict(self) -> dict:
        """JSON-friendly copy of every field, for debug traces."""
        def plain(value):
            if isinstance(value, list):
                return [plain(v) for v in value]
            if isinstance(value, Constraint):
                return value.model_dump(mode="json")
            return value

        return {f.name: plain(getattr(self, f.name)) for f in fields(self)}


def _as_text(value) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if isinstance(value, dict):
        return " ".join(str(v) for v in value.values() if v)
    return str(value)


def route(plan: QueryPlan, catalog: FieldCatalog, backends: Backends = Backends()) -> ExecutionPlan:
    ex = ExecutionPlan(target=plan.target, text_mode=backends.text_mode)
    text_parts: list[str] = [plan.text_query] if plan.text_query else []
    ex.text_is_free = bool(plan.text_query)
    text_temporals: set[str] = set()

    for c in plan.constraints:
        spec = catalog.get(c.field)
        if spec is None or plan.target not in spec.targets:
            # Unknown to the structured side: keep the intent by searching it as text.
            ex.notes.append(f"'{c.field}' is not filterable for {plan.target}; searched as text instead")
            text_parts.append(_as_text(c.value))
            ex.text_is_free = True
            continue
        if spec.backend is not Backend.TEXT and not backends.graph:
            # Without the graph a hard filter can only become a ranking hint in the text query.
            # Numeric ranges and negations have no useful text form, so those are dropped.
            if not c.negate and c.op is not Op.RANGE:
                ex.notes.append(f"graph disabled: '{c.field}' searched as text instead")
                text_parts.append(_as_text(c.value))
            else:
                ex.notes.append(f"graph disabled: dropped '{c.describe()}'")
            continue
        if spec.backend is Backend.GRAPH:
            ex.graph.append(c)
        elif spec.backend is Backend.EXPAND:
            if ex.text_mode is None:  # expansions are text searches themselves
                ex.notes.append(f"text search disabled: dropped '{c.describe()}'")
            else:
                ex.expansions.append(c)
        elif not c.negate:  # negated free text has no sensible semantic meaning; drop it
            text_parts.append(_as_text(c.value))
            if spec.temporal:
                text_temporals.add(c.temporal.value)

    text = " ".join(p for p in text_parts if p and p.strip()).strip()
    if text and ex.text_mode is None:
        ex.notes.append(f"text search disabled: ignored '{text}'")
        text = ""
    ex.text_query = text or None
    # Only one unambiguous, specific temporal can scope the text search.
    if ex.text_query and len(text_temporals) == 1 and "any" not in text_temporals:
        ex.text_temporal = text_temporals.pop()
    if not (ex.graph or ex.expansions or ex.text_query) and ex.text_mode is not None:
        # Nothing structured and nothing left over: fall back to searching the raw query.
        ex.text_query = plan.query
        ex.text_is_free = True
    return ex
