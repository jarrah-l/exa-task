"""Graph model for people and companies on Neo4j: schema, bulk load, and constraint → Cypher compilation.

Schema
    (:Person {id, name, headline, title, company, seniority, function, location, location_norm,
             total_months, prior})
    (:Company {key, name, name_norm, aliases, industry, industry_norm, categories, tags, employees, founded_year,
               total_funding, revenue, is_public, location_norm, in_corpus, prior})
    (:School {key, name})
    (:Person)-[:WORKED_AT {title, title_norm, seniority, function, from_year, to_year, is_current, months}]->(:Company)
    (:Person)-[:STUDIED_AT {degree, degree_norm, from_year, to_year}]->(:School)

Job attributes (title, seniority, dates) live on the WORKED_AT relationship rather than on a separate
Position node: queries always traverse person→company anyway, and it keeps "same job" constraints a
single pattern. ``*_norm`` properties are pre-folded/padded strings so matching is a cheap CONTAINS.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from peoplesearch.core import trace
from peoplesearch.core.catalog import FieldKind
from peoplesearch.core.interfaces import GraphHit
from peoplesearch.core.plan import Constraint, Op, Temporal
from peoplesearch.core.results import Evidence
from peoplesearch.infra.neo4j_client import Neo4jClient

from .catalog import COMPANY, EDU, JOB, PERSON, STAFF, CATALOG
from .ingest.records import Corpus
from .normalize import fold, norm_company


# --------------------------------------------------------------------------- compilation

class _Params:
    def __init__(self) -> None:
        self.values: dict[str, Any] = {}

        self.names = 0
        # Uncorrelated ``CALL { ... RETURN collect(key) AS k }`` blocks that run before the main MATCH,
        # one per nested plan, and the list variables they bind (see ``_precomputed``).
        self.preludes: list[str] = []
        self.lists: list[str] = []
        # Key list variable -> its evidence list [{key, n, via}] (see ``_precomputed``).
        self.evidence: dict[str, str] = {}
        # id(constraint) -> key list variable, for constraints compiled through a prelude.
        self.list_of: dict[int, str] = {}

    def __call__(self, value: Any) -> str:
        name = f"p{len(self.values)}"
        self.values[name] = value
        return f"${name}"

    def var(self, prefix: str) -> str:
        """A fresh Cypher variable name, so nested subqueries never capture an outer variable."""
        self.names += 1
        return f"{prefix}_{self.names}"


def _range(expr: str, value: list, P: _Params) -> str:
    lo, hi = (value + [None, None])[:2]
    parts = [f"{expr} IS NOT NULL"]
    if lo is not None:
        parts.append(f"{expr} >= {P(lo)}")
    if hi is not None:
        parts.append(f"{expr} <= {P(hi)}")
    return " AND ".join(parts)


def _terms(value) -> list[str]:
    return [fold(v) for v in value if fold(v)]


def _word_match(expr: str, value, P: _Params) -> str:
    # Left-padded so 'engineer' matches 'engineering' but 'cto' does not match 'director'.
    return f"any(t IN {P(_terms(value))} WHERE {expr} CONTAINS (' ' + t))"


def _anchored(c: Constraint) -> bool:
    """Whether a constraint names specific entities (by name, or as a nested plan's collected keys), so a
    query can start from an index seek on them."""
    return (bool(c.resolved) or c.where is not None) and not _is_tags(c) and c.required and not c.negate


def _precomputed(target: str, constraints: Sequence[Constraint], P: _Params) -> str:
    """Compile a nested plan into a prelude that collects its matching keys once, and return the list
    variable. Keeps the whole multi-hop query one statement while letting the outer MATCH start from
    an index seek on those keys, instead of re-checking the nested pattern for every outer row.

    When the nested plan names entities ("used to work at X"), the prelude's own MATCH starts from them
    and walks out, rather than scanning every node of the target type and testing each one.
    """
    node, key = (P.var("n"), "key") if target == COMPANY else (P.var("n"), "id")
    label = "Company" if target == COMPANY else "Person"
    match, first, rest, via = f"({node}:{label})", [], list(constraints), []
    if target == COMPANY:
        anchor = next((c for c in rest if _scope_of(c) == STAFF and _anchored(c)), None)
        if anchor is not None:
            pattern, where = _staff_match(anchor, {"c": node}, P, via=via)
            match, first = pattern.replace(f"({node})", f"({node}:Company)", 1), [where]
            rest = [c for c in rest if c is not anchor]
    else:
        scoped = [c for c in rest if c.required and not c.negate and _scope_of(c) in (JOB, EDU)
                  and CATALOG.get(c.field).kind is not FieldKind.TEXT and c.field in CONDITIONS]
        group = next((g for g in _group(scoped) if any(_anchored(c) for c in g.constraints)), None)
        if group is not None:
            v = ({"p": node, "w": P.var("w"), "c": P.var("c")} if group.scope == JOB
                 else {"p": node, "e": P.var("e"), "s": P.var("s")})
            match = (f"({node}:Person)-[{v['w']}:WORKED_AT]->({v['c']}:Company)" if group.scope == JOB
                     else f"({node}:Person)-[{v['e']}:STUDIED_AT]->({v['s']}:School)")
            first = [x for x in [_temporal(group.temporal, v)] + [CONDITIONS[c.field](c, v, P) for c in group.constraints] if x]
            rest = [c for c in rest if not any(c is g for g in group.constraints)]
            if group.scope == JOB:
                inner = next((P.list_of[id(c)] for c in group.constraints if id(c) in P.list_of), None)
                via.append(f"coalesce({v['w']}.title, '?') + ' @ ' + {v['c']}.name"
                           + (_chain(inner, f"{v['c']}.key", P) if inner else ""))
            else:
                via.append(f"{v['s']}.name")
    conds = first + _entity_conds(target, rest, node, P)
    out, ev = P.var("k"), P.var("kv")
    # Earlier preludes (this plan's own nested plans) are imported so their lists can be used here.
    # Each prelude also returns, per key, how many related records qualified it and two of them
    # (``via``), so results can show the whole chain and rank by how strongly they are linked.
    imports = ", ".join(P.lists + [P.evidence[x] for x in P.lists])
    P.preludes.append(
        f"CALL ({imports}) {{ MATCH {match}" + (f" WHERE {' AND '.join(conds)}" if conds else "")
        + f" WITH {node}, collect(DISTINCT {via[0] if via else 'null'}) AS vias"
        + f" RETURN collect({node}.{key}) AS {out}, collect({{key: {node}.{key}, n: size(vias), via: vias[..2]}}) AS {ev} }}")
    P.lists.append(out)
    P.evidence[out] = ev
    return out


def _chain(keys: str, key_expr: str, P: _Params) -> str:
    """Cypher appending the evidence of the nested match that qualified ``key_expr`` ("" if none)."""
    return f" + coalesce(' <- ' + head([e IN {P.evidence[keys]} WHERE e.key = {key_expr} | e.via[0]]), '')"


def _with_preludes(cypher: str, P: _Params) -> str:
    """Put the preludes first and carry their list variables through every WITH."""
    if not P.preludes:
        return cypher
    carry = "".join(", " + x for x in P.lists)
    carry += "".join(", " + P.evidence[x] for x in P.lists)
    cypher = cypher.replace("\nWITH p,", f"\nWITH p{carry},").replace("\nWITH p ", f"\nWITH p{carry} ")
    cypher = cypher.replace("\nWITH c,", f"\nWITH c{carry},").replace("\nWITH c ", f"\nWITH c{carry} ")
    return "\n".join(P.preludes) + "\n" + cypher


def _employer(c: Constraint, v: dict, P: _Params) -> str:
    if c.where is not None and c.resolved is None:  # a structural nested plan, compiled in place
        keys = _precomputed(COMPANY, c.where.constraints, P)
        P.list_of[id(c)] = keys
        return f"{v['c']}.key IN {keys}"
    if c.resolved is not None and c.where is not None:
        return f"{v['c']}.key IN {P(c.resolved)}"
    if c.resolved:
        return f"{v['c']}.key IN {P(c.resolved)}"
    names = [norm_company(x) for x in c.value]
    return f"({v['c']}.name_norm IN {P(names)} OR any(a IN {v['c']}.aliases WHERE a IN {P(names)}))"


def _industry(c: Constraint, v: dict, P: _Params) -> str:
    if c.resolved:  # exact match on corpus tag values chosen by embedding nearest neighbour
        return f"any(t IN {v['c']}.tags WHERE t IN {P(c.resolved)})"
    terms = P(_terms(c.value))
    node = v["c"]
    return (f"(any(t IN {terms} WHERE {node}.industry_norm CONTAINS (' ' + t)) "
            f"OR any(t IN {terms} WHERE any(k IN {node}.categories WHERE k CONTAINS t)))")


def _is_tags(c: Constraint) -> bool:
    spec = CATALOG.get(c.field)
    return spec is not None and spec.kind is FieldKind.TAGS


def _school(c: Constraint, v: dict, P: _Params) -> str:
    return f"{v['s']}.key IN {P(c.resolved)}" if c.resolved else f"{v['s']}.key IN {P(_terms(c.value))}"


def _staff_match(c: Constraint, v: dict, P: _Params, person: str = "",
                 via: list[str] | None = None) -> tuple[str, str]:
    """Pattern and condition linking company ``v['c']`` to a current employee who satisfies ``c``.

    ``person`` names the employee node, for queries that count or list them. ``via``, if given, receives
    a Cypher string expression describing that employee, for evidence.
    """
    c_ = v["c"]
    person = person or P.var("m")
    if c.field == "employee":
        return _employee_match(c, c_, P, person, via)
    w, x, o, s = P.var("w"), P.var("x"), P.var("o"), P.var("s")
    if c.field == "staff_past_employer":
        # Previously at the other company, and not merely a second current role there.
        other = _employer(c, {"c": o}, P)
        if via is not None:
            via.append(f"{person}.name + ', ' + coalesce({w}.title, '?') + ', ex-' + {o}.name")
        return (f"({c_})<-[{w}:WORKED_AT]-({person}:Person)-[{x}:WORKED_AT]->({o}:Company)",
                f"{w}.is_current AND NOT {x}.is_current AND {o} <> {c_} AND {other}")
    school = _school(c, {"s": s}, P)
    founder = ""
    if c.field == "founder_school":
        founder = (f" AND ({w}.seniority = 'Founder' OR "
                   f"{_word_match(f'{w}.title_norm', ['founder', 'co founder', 'cofounder'], P)})")
    if via is not None:
        via.append(f"{person}.name + ', ' + coalesce({w}.title, '?') + ', studied at ' + {s}.name")
    return (f"({c_})<-[{w}:WORKED_AT]-({person}:Person)-[:STUDIED_AT]->({s}:School)",
            f"{w}.is_current{founder} AND {school}")


def bound_on_link(c: Constraint) -> list[Constraint]:
    """The nested plan's job facts that describe the person's job at the *linking* company.

    For ``employee`` (a company's people), job facts (seniority, function...) that are not tied to an
    employer of their own describe the role at this company: "companies founded by ex-Googlers" is a
    Founder job here plus a former job at Google. A fact shares the time frame of a nested employer
    only when the plan gives both the same explicit temporal ("a former Airbnb product manager").
    These are checked on the linking job, not when the nested plan runs. Derived from the catalog
    (scope and links), not from field names.
    """
    if c.field != "employee" or c.where is None:
        return []
    inner = [ic for ic in c.where.constraints if ic.required and not ic.negate and _scope_of(ic) == JOB]
    anchored = {ic.temporal for ic in inner if CATALOG.get(ic.field).links}
    return [ic for ic in inner if not CATALOG.get(ic.field).links and CATALOG.get(ic.field).kind is not FieldKind.TEXT
            and (ic.temporal is Temporal.ANY or ic.temporal not in anchored)]


def _employee_match(c: Constraint, company: str, P: _Params, person: str,
                    via: list[str] | None = None) -> tuple[str, str]:
    """A person matching the nested plan whose job at ``company`` satisfies the facts ``bound_on_link``
    assigns to it. The nested plan is either already executed (ids in ``c.resolved``) or compiled here."""
    w = P.var("w")
    v = {"p": person, "w": w, "c": company}
    bound = bound_on_link(c)
    if c.resolved is not None:
        conds = [f"{person}.id IN {P(c.resolved)}"]
    else:
        rest = [x for x in (c.where.constraints if c.where is not None else []) if not any(x is b for b in bound)]
        inner = _precomputed(PERSON, rest, P) if rest else None
        conds = [f"{person}.id IN {inner}"] if inner else []
        if via is not None:
            via.append(f"{person}.name + ', ' + coalesce({w}.title, '?')" + (_chain(inner, f"{person}.id", P) if inner else ""))
    for ic in bound:
        conds += [x for x in (_temporal(ic.temporal, v), CONDITIONS[ic.field](ic, v, P)) if x]
    conds += [x for x in [_temporal(c.temporal, v)] if x]
    conds += _elsewhere(c, company, P)
    return f"({company})<-[{w}:WORKED_AT]-({person}:Person)", " AND ".join(conds) or "true"


def _elsewhere(c: Constraint, company: str, P: _Params) -> list[str]:
    """Keep the linking company apart from the companies the nested plan's own jobs are at.

    "Startups founded by ex-Chime people" links a company to someone whose *other* job was at Chime;
    without this, Chime links to itself through any of its own staff (the same job read twice).
    """
    out = []
    for ic in c.where.constraints if c.where is not None else []:
        spec = CATALOG.get(ic.field)
        if not (ic.required and not ic.negate and _scope_of(ic) == JOB and spec.links == COMPANY):
            continue
        if id(ic) in P.list_of:
            out.append(f"NOT {company}.key IN {P.list_of[id(ic)]}")
        elif ic.resolved:
            out.append(f"NOT {company}.key IN {P(ic.resolved)}")
    return out


def _entity_conds(target: str, constraints: Sequence[Constraint], var: str, P: _Params) -> list[str]:
    """Conditions on node ``var`` for a nested plan's graph constraints (hard ones and negations).

    Soft constraints and text-backed fields are left out: a nested plan with text is executed by the
    pipeline instead (see ``inlines``), and soft ones only rank, which a nested filter cannot do.
    """
    conds = []
    usable = [c for c in constraints if (c.required or c.negate) and c.field in CONDITIONS
              and CATALOG.get(c.field).kind is not FieldKind.TEXT]
    if target == COMPANY:
        for c in usable:
            cond = CONDITIONS[c.field](c, {"c": var}, P)
            conds.append(f"NOT ({cond})" if c.negate else cond)
        return conds
    hard = [c for c in usable if not c.negate]
    conds += [CONDITIONS[c.field](c, {"p": var}, P) for c in hard if _scope_of(c) is None]
    groups = [(g.scope, g.temporal, g.constraints, False) for g in _group([c for c in hard if _scope_of(c)])]
    groups += [(_scope_of(c), c.temporal, [c.model_copy(update={"negate": False})], True)
               for c in usable if c.negate]
    for scope, temporal, cs, negate in groups:
        if scope is None:
            cond = CONDITIONS[cs[0].field](cs[0], {"p": var}, P)
            conds.append(f"NOT ({cond})" if negate else cond)
            continue
        if scope == JOB:
            v = {"p": var, "w": P.var("w"), "c": P.var("c")}
            pattern = f"({var})-[{v['w']}:WORKED_AT]->({v['c']}:Company)"
        else:
            v = {"p": var, "e": P.var("e"), "s": P.var("s")}
            pattern = f"({var})-[{v['e']}:STUDIED_AT]->({v['s']}:School)"
        where = [x for x in [_temporal(temporal, v)] + [CONDITIONS[c.field](c, v, P) for c in cs] if x]
        exists = f"EXISTS {{ MATCH {pattern}" + (f" WHERE {' AND '.join(where)}" if where else "") + " }"
        conds.append(f"NOT {exists}" if negate else exists)
    return conds


def _staff(c: Constraint, v: dict, P: _Params) -> str:
    """Company conditions that hold through one of its current employees."""
    pattern, where = _staff_match(c, v, P)
    return f"EXISTS {{ MATCH {pattern} WHERE {where} }}"


# What a count counts in each scope: the distinct related node at the far end of the scope's pattern.
COUNT_UNITS = {JOB: "employers", EDU: "schools", STAFF: "current employees"}
# Example names given in count evidence.
COUNT_EXAMPLES = 3


def _counted(constraints: Sequence[Constraint]) -> Constraint | None:
    """The constraint to count related records for and rank by, if any (validation allows one)."""
    return next((c for c in constraints if c.aggregate and c.required and not c.negate and _scope_of(c)), None)


def _count_evidence(c: Constraint, n: int, examples: list[str]) -> Evidence:
    """E.g. "5 current employees matching staff past employer: Meta (e.g. A, B, C)"."""
    values = ", ".join(map(str, c.value)) if isinstance(c.value, list) else str(c.value)
    names = ", ".join(x for x in examples if x)
    return Evidence(kind="graph", field=c.field,
                    text=f"{n} {COUNT_UNITS[_scope_of(c)]} matching {c.field.replace('_', ' ')}: {values}"
                         + (f" (e.g. {names})" if names else ""))


# field -> condition builder. ``v`` maps role names (p, w, c, e, s) to Cypher variables in scope.
CONDITIONS: dict[str, Callable[[Constraint, dict, _Params], str]] = {
    "employer": _employer,
    "company": _employer,
    "title": lambda c, v, P: _word_match(f"{v['w']}.title_norm", c.value, P),
    "seniority": lambda c, v, P: f"{v['w']}.seniority IN {P(list(c.value))}",
    "function": lambda c, v, P: f"{v['w']}.function IN {P(list(c.value))}",
    "employer_industry": _industry,
    "industry": _industry,
    "employer_size": lambda c, v, P: _range(f"{v['c']}.employees", c.value, P),
    "headcount": lambda c, v, P: _range(f"{v['c']}.employees", c.value, P),
    "founded_year": lambda c, v, P: _range(f"{v['c']}.founded_year", c.value, P),
    "total_funding": lambda c, v, P: _range(f"{v['c']}.total_funding", c.value, P),
    "revenue": lambda c, v, P: _range(f"{v['c']}.revenue", c.value, P),
    "school": _school,
    "staff_past_employer": _staff,
    "staff_school": _staff,
    "founder_school": _staff,
    "employee": _staff,
    "degree": lambda c, v, P: _word_match(f"{v['e']}.degree_norm", c.value, P),
    "graduation_year": lambda c, v, P: _range(f"{v['e']}.to_year", c.value, P),
    # Stored in months (the source data's unit); asked for in years.
    "years_experience": lambda c, v, P: _range(f"{v['p']}.total_months",
                                               [None if y is None else y * 12 for y in c.value], P),
    "location": lambda c, v, P: f"any(t IN {P(_terms(c.value))} WHERE {v['p']}.location_norm CONTAINS t)",
    "company_location": lambda c, v, P: f"any(t IN {P(_terms(c.value))} WHERE {v['c']}.location_norm CONTAINS t)",
}


def _temporal(t: Temporal, v: dict) -> str | None:
    w, p, c = v.get("w"), v.get("p"), v.get("c")
    if not w or t is Temporal.ANY:
        return None
    if t is Temporal.CURRENT:
        return f"{w}.is_current"
    if t is Temporal.PAST:
        return f"NOT {w}.is_current"
    # FORMER: held it before and does not hold a current role at the same company now.
    return f"NOT {w}.is_current AND NOT EXISTS {{ MATCH ({p})-[x:WORKED_AT]->({c}) WHERE x.is_current }}"


def _scope_of(c: Constraint) -> str | None:
    spec = CATALOG.get(c.field)
    return spec.scope if spec else None


@dataclass
class _Group:
    """Hard constraints that must hold on one related record (one job, one degree)."""

    scope: str
    temporal: Temporal
    constraints: list[Constraint] = field(default_factory=list)


def _group(constraints: list[Constraint]) -> list[_Group]:
    """Group scoped hard constraints by (scope, temporal).

    Heuristic: constraints with temporal ANY join an existing group of the same scope, preferring
    the CURRENT one, so "engineers at Google (current)" constrains a single job instead of
    "currently at Google, and an engineer somewhere at some point".
    """
    groups: list[_Group] = []
    deferred: list[Constraint] = []
    for c in constraints:
        if c.temporal is Temporal.ANY:
            deferred.append(c)
            continue
        g = next((g for g in groups if g.scope == _scope_of(c) and g.temporal == c.temporal), None)
        if g is None:
            g = _Group(_scope_of(c), c.temporal)
            groups.append(g)
        g.constraints.append(c)
    for c in deferred:
        same = [g for g in groups if g.scope == _scope_of(c)]
        g = next((g for g in same if g.temporal is Temporal.CURRENT), same[0] if same else None)
        if g is None:
            g = _Group(_scope_of(c), Temporal.ANY)
            groups.append(g)
        g.constraints.append(c)
    return groups


_SCOPE_PATTERN = {
    JOB: ("(p)-[{w}:WORKED_AT]->({c}:Company)", "w", "c"),
    EDU: ("(p)-[{e}:STUDIED_AT]->({s}:School)", "e", "s"),
}
_SCOPE_EVIDENCE = {
    JOB: "{{title: {w}.title, org: {c}.name, from: {w}.from_year, to: {w}.to_year, current: {w}.is_current}}",
    EDU: "{{title: {e}.degree, org: {s}.name, from: {e}.from_year, to: {e}.to_year, current: false}}",
}


def _scope_vars(scope: str, i: int) -> dict[str, str]:
    if scope == JOB:
        return {"p": "p", "w": f"w{i}", "c": f"c{i}"}
    return {"p": "p", "e": f"e{i}", "s": f"s{i}"}


def _exists(scope: str | None, c: Constraint, P: _Params, i: int) -> str:
    """``EXISTS { ... }`` for a single constraint (used for negations and soft constraints)."""
    if scope is None:
        return CONDITIONS[c.field](c, {"p": "p"}, P)
    v = _scope_vars(scope, i)
    pattern = _SCOPE_PATTERN[scope][0].format(**v)
    conds = [x for x in (_temporal(c.temporal, v), CONDITIONS[c.field](c, v, P)) if x]
    return f"EXISTS {{ MATCH {pattern} WHERE {' AND '.join(conds)} }}"


def compile_person_query(constraints: Sequence[Constraint], limit: int) -> tuple[str, dict, list[_Group]]:
    P = _Params()
    hard = [c for c in constraints if c.required and not c.negate]
    person_conds = [CONDITIONS[c.field](c, {"p": "p"}, P) for c in hard if _scope_of(c) is None]
    groups = _group([c for c in hard if _scope_of(c) is not None])

    n = len(groups)
    for c in (c for c in constraints if c.negate):
        person_conds.append("NOT " + _exists(_scope_of(c), c.model_copy(update={"negate": False}), P, n))
        n += 1
    soft = []
    for c in (c for c in constraints if not c.required and not c.negate):
        soft.append(f"CASE WHEN {_exists(_scope_of(c), c, P, n)} THEN 1 ELSE 0 END")
        n += 1

    # Anchor the query on the most selective group (one naming specific entities), so Neo4j starts
    # from an index seek on those companies/schools instead of scanning every person.
    # (Resolved tag lists are not index seeks, so they don't anchor.)
    groups.sort(key=lambda g: not any((c.resolved or c.where is not None) and not _is_tags(c) for c in g.constraints))
    counted = _counted(constraints)
    lines: list[str] = []
    carried: list[str] = []
    for i, g in enumerate(groups):
        v = _scope_vars(g.scope, i)
        conds = [x for x in [_temporal(g.temporal, v)] + [CONDITIONS[c.field](c, v, P) for c in g.constraints] if x]
        pattern = _SCOPE_PATTERN[g.scope][0].format(**v).replace("(p)", "(p:Person)" if i == 0 else "(p)")
        lines.append(f"MATCH {pattern}" + (f" WHERE {' AND '.join(conds)}" if conds else ""))
        ev = _SCOPE_EVIDENCE[g.scope].format(**v)
        nested = next((P.list_of[id(c)] for c in g.constraints if id(c) in P.list_of), None)
        if nested:  # the job's employer qualified through a nested plan: say how, and how strongly
            link = f"head([e IN {P.evidence[nested]} WHERE e.key = {v['c']}.key])"
            ev = ev[:-1] + f", via: {link}.via, links: {link}.n}}"
        # The counted group also counts its distinct far-end nodes (employers, schools) per person.
        # Counted by name, so one company split across several nodes (two "Amazon" records) counts once.
        far = v.get("c") or v.get("s")
        count = (f", count(DISTINCT {far}.name) AS n, collect(DISTINCT {far}.name)[..{COUNT_EXAMPLES}] AS examples"
                 if counted in g.constraints else "")
        lines.append(f"WITH p{''.join(', ' + x for x in carried)}, collect(DISTINCT {ev})[..2] AS g{i}{count}")
        if i == 0 and person_conds:
            lines.append("WHERE " + " AND ".join(person_conds))
        carried.append(f"g{i}")
        if count:
            carried += ["n", "examples"]
    if not groups:
        lines.append("MATCH (p:Person)" + (f" WHERE {' AND '.join(person_conds)}" if person_conds else ""))
    group_vars = [x for x in carried if x.startswith("g")]
    count_vars = "" if counted is None else ", n, examples"
    lines.append(f"WITH p, [{', '.join(group_vars)}] AS groups{count_vars}, {' + '.join(soft) or '0'} AS soft")
    # With nested plans, more qualifying related records (more ex-Google founders) rank first.
    links = (f", reduce(t = 0, g IN groups | t + reduce(u = 0, j IN g | u + coalesce(j.links, 0))) AS links"
             if P.list_of else "")
    lines.append(f"RETURN p.id AS id, p.prior AS prior, p.location AS location, groups{count_vars}, soft{links} "
                 f"ORDER BY {'n DESC, ' if counted is not None else ''}soft DESC{', links DESC' if links else ''}, "
                 f"prior DESC{', p.id' if links else ''} LIMIT {P(limit)}")
    return _with_preludes("\n".join(lines), P), P.values, groups


def compile_company_query(constraints: Sequence[Constraint], limit: int) -> tuple[str, dict]:
    """Companies matching ``constraints``. A counted constraint (``aggregate``) becomes a match on the
    company's people, aggregated per company, so results are ordered by how many people satisfy it."""
    P = _Params()
    v = {"c": "c"}
    counted = _counted(constraints)
    match, conds, carried = "(c:Company)", ["c.in_corpus"], ""
    if counted is not None:
        match, where = _staff_match(counted, v, P, person="m_")
        match = match.replace("(c)", "(c:Company)", 1)
        conds.append(where)
    soft = []
    chains = []
    for c in constraints:
        if c is counted:
            continue
        if c.required and not c.negate and ((c.where is not None and c.resolved is None)
                                            or (_scope_of(c) == STAFF and _anchored(c))):
            # A fact about the company's people (a nested plan, or named schools/employers): collect the
            # qualifying companies (with how and how many) once, walking out from the named entities,
            # then filter on them. Checking it per company instead scans every company's staff.
            keys = _precomputed(COMPANY, [c], P)
            conds.append(f"c.key IN {keys}")
            chains.append(f"head([e IN {P.evidence[keys]} WHERE e.key = c.key])")
            continue
        cond = CONDITIONS[c.field](c, v, P)
        if not c.required:
            soft.append(f"CASE WHEN {cond} THEN 1 ELSE 0 END")
        else:
            conds.append(f"NOT ({cond})" if c.negate else cond)
    lines = [f"MATCH {match} WHERE {' AND '.join(conds)}"]
    if counted is not None:
        lines.append(f"WITH c, count(DISTINCT m_) AS n, collect(DISTINCT m_.name)[..{COUNT_EXAMPLES}] AS examples")
        carried = ", n, examples"
    lines.append(f"WITH c{carried}, {' + '.join(soft) or '0'} AS soft")
    order = "n DESC, " if counted is not None else ""
    chain = ""
    if chains:
        chain = f", [{', '.join(chains)}] AS chain, reduce(t = 0, e IN [{', '.join(chains)}] | t + e.n) AS links"
    lines.append(f"RETURN c.key AS id, c.prior AS prior, soft{carried}{chain}, c{{.industry, .employees, .founded_year, "
                 ".total_funding, .revenue} AS facts")
    # Ties broken by key for nested queries, so their order (and P@k) doesn't depend on the query plan.
    lines.append(f"ORDER BY {order}soft DESC{', links DESC' if chains else ''}, prior DESC{', c.key' if chains else ''} "
                 f"LIMIT {P(limit)}")
    return _with_preludes("\n".join(lines), P), P.values


def _fmt_span(g: dict) -> str:
    end = "present" if g.get("current") else (g.get("to") or "?")
    return f"{g.get('from') or '?'}–{end}"


def _money(x: float) -> str:
    return f"${x / 1e9:.1f}B" if x >= 1e9 else f"${x / 1e6:.0f}M" if x >= 1e6 else f"${x:,.0f}"


# Longest evidence card handed to the verifier, in characters.
CARD_CHARS = 600
PAST_JOBS_SHOWN = 3
COMPANY_TAGS_SHOWN = 8


def _job_line(job: dict) -> str:
    when = f"{job.get('from') or '?'}-{'now' if job.get('current') else (job.get('to') or '?')}"
    industry = f" ({job['industry']})" if job.get("industry") else ""
    return f"{'Current' if job.get('current') else 'Past'}: {job.get('title') or '?'} at {job.get('company') or '?'}" \
           f"{industry} ({when})"


def person_card(row: dict) -> str:
    """Plain-text facts about a person: headline, experience, current jobs, recent past jobs, schools."""
    p = row["person"]
    jobs = [j for j in row["jobs"] if j.get("title") or j.get("company")]
    current = [j for j in jobs if j.get("current")]
    past = sorted((j for j in jobs if not j.get("current")),
                  key=lambda j: (j.get("to") or 0, j.get("from") or 0), reverse=True)[:PAST_JOBS_SHOWN]
    lines = [p.get("name") or "", p.get("headline") or ""]
    if p.get("total_months"):
        lines.append(f"{p['total_months'] / 12:.0f} years of experience")
    lines += [_job_line(j) for j in current + past]
    schools = [f"{s['school']} ({s['degree']})" if s.get("degree") else s["school"]
               for s in row["schools"] if s.get("school")]
    if schools:
        lines.append("Education: " + "; ".join(schools[:3]))
    return "\n".join(line for line in lines if line)[:CARD_CHARS]


def company_card(c: dict) -> str:
    """Plain-text facts about a company: industry, tags, size and age."""
    facts = [c.get("name") or "", c.get("industry") or ""]
    if c.get("categories"):
        facts.append("Tags: " + ", ".join(c["categories"][:COMPANY_TAGS_SHOWN]))
    if c.get("employees") or c.get("size_range"):
        facts.append(f"Headcount: {c.get('employees') or c['size_range']}")
    if c.get("founded_year"):
        facts.append(f"Founded {c['founded_year']}")
    return "\n".join(f for f in facts if f)[:CARD_CHARS]


# --------------------------------------------------------------------------- store

class PeopleGraph:
    """``GraphStore`` for people and companies backed by Neo4j."""

    def __init__(self, client: Neo4jClient):
        self.db = client

    # ---- read ----

    def bound_on_link(self, c: Constraint) -> list[Constraint]:
        return bound_on_link(c)

    def inlines(self, c: Constraint) -> bool:
        """Whether a nested plan can be compiled into the outer query (all graph, no text search);
        otherwise the pipeline executes it first and passes its ids. Soft text facts count too: inlining
        would drop them ("companies founded by ex-Google engineers" must still look at "engineer")."""
        return c.where is not None and not c.where.text_query and all(
            (spec := CATALOG.get(x.field)) is not None and spec.backend.value == "graph"
            and (x.where is None or x.resolved is not None or self.inlines(x))
            for x in c.where.constraints)

    def find(self, target: str, constraints: Sequence[Constraint], limit: int) -> list[GraphHit]:
        if target == COMPANY:
            return self._find_companies(constraints, limit)
        cypher, params, groups = compile_person_query(constraints, limit)
        trace.record("graph.cypher", cypher=cypher, params=_brief(params))
        counted = _counted(constraints)
        hits = []
        for row in self.db.read(cypher, **params):
            ev = []
            for g, matches in zip(groups, row["groups"]):
                fields = ", ".join(sorted({c.field for c in g.constraints}))
                for m in matches:
                    via = "; ".join(m.get("via") or [])
                    ev.append(Evidence(kind="graph", field=fields,
                                       text=f"{m['title'] or '?'} @ {m['org']} ({_fmt_span(m)})"
                                            + (f" <- {via}" if via else "")))
            if any(c.field == "location" and c.required for c in constraints):
                ev.append(Evidence(kind="graph", field="location", text=f"Based in {row['location']}"))
            count = row.get("n")
            if counted is not None:
                ev.insert(0, _count_evidence(counted, count, row["examples"]))
            hits.append(GraphHit(row["id"], ev, row["soft"], row["prior"] or 0.0, count=count))
        return hits

    def _find_companies(self, constraints: Sequence[Constraint], limit: int) -> list[GraphHit]:
        cypher, params = compile_company_query(constraints, limit)
        trace.record("graph.cypher", cypher=cypher, params=_brief(params))
        used = {c.field for c in constraints}
        counted = _counted(constraints)
        hits = []
        for row in self.db.read(cypher, **params):
            f = row["facts"]
            facts = {
                "industry": f.get("industry"),
                "headcount": f.get("employees"),
                "founded_year": f.get("founded_year"),
                "total_funding": f.get("total_funding") and _money(f["total_funding"]),
                "revenue": f.get("revenue") and _money(f["revenue"]),
            }
            ev = [Evidence(kind="graph", field=k, text=f"{k.replace('_', ' ')}: {v}")
                  for k, v in facts.items() if k in used and v is not None]
            for link in row.get("chain") or []:
                if link and link.get("via"):
                    ev.append(Evidence(kind="graph", field="employee",
                                       text=f"{link['n']} linked: " + "; ".join(link["via"])))
            count = row.get("n")
            if counted is not None:
                ev.insert(0, _count_evidence(counted, count, row["examples"]))
            hits.append(GraphHit(row["id"], ev, row["soft"], row["prior"] or 0.0, count=count))
        return hits

    def describe(self, target: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        if not ids:
            return {}
        if target == COMPANY:
            rows = self.db.read(
                "MATCH (c:Company) WHERE c.key IN $ids RETURN c.key AS id, "
                "c{.name, .industry, .size_range, .website, .hq} AS card", ids=list(ids))
        else:
            rows = self.db.read(
                "MATCH (p:Person) WHERE p.id IN $ids RETURN p.id AS id, "
                "p{.name, .headline, .title, .company, .location, .linkedin_url, .duplicate_ids} AS card", ids=list(ids))
        return {r["id"]: r["card"] for r in rows}

    def cards(self, target: str, ids: Sequence[str]) -> dict[str, str]:
        """One evidence card per id (see ``person_card``/``company_card``), fetched in a single query.

        Company descriptions are not stored in the graph, so company cards carry structured facts only.
        """
        if not ids:
            return {}
        if target == COMPANY:
            rows = self.db.read(
                "MATCH (c:Company) WHERE c.key IN $ids "
                "RETURN c.key AS id, c{.name, .industry, .categories, .employees, .size_range, .founded_year} AS card",
                ids=list(ids))
            return {r["id"]: company_card(r["card"]) for r in rows}
        rows = self.db.read(
            "MATCH (p:Person) WHERE p.id IN $ids "
            "OPTIONAL MATCH (p)-[w:WORKED_AT]->(c:Company) "
            "WITH p, collect({title: w.title, company: c.name, industry: c.industry, from: w.from_year, "
            "to: w.to_year, current: w.is_current}) AS jobs "
            "OPTIONAL MATCH (p)-[e:STUDIED_AT]->(s:School) "
            "RETURN p.id AS id, p{.name, .headline, .total_months} AS person, jobs, "
            "collect({school: s.name, degree: e.degree}) AS schools", ids=list(ids))
        return {r["id"]: person_card(r) for r in rows}

    # ---- write ----

    SCHEMA = [
        "CREATE CONSTRAINT person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT company_key IF NOT EXISTS FOR (c:Company) REQUIRE c.key IS UNIQUE",
        "CREATE CONSTRAINT school_key IF NOT EXISTS FOR (s:School) REQUIRE s.key IS UNIQUE",
        "CREATE INDEX company_name IF NOT EXISTS FOR (c:Company) ON (c.name_norm)",
        "CREATE INDEX company_in_corpus IF NOT EXISTS FOR (c:Company) ON (c.in_corpus)",
    ]

    def load(self, corpus: Corpus) -> dict[str, int]:
        self.db.run_autocommit("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS")
        for stmt in self.SCHEMA:
            self.db.write(stmt)
        companies = []
        for c in corpus.companies.values():
            row = {k: v for k, v in c.items() if not k.startswith("_")}
            # Tie-break prior for companies: bigger (log headcount) first.
            row["prior"] = round(math.log1p(c.get("employees") or 0) / math.log1p(100_000), 4)
            companies.append(row)
        counts = {
            "people": self.db.write_batches("UNWIND $rows AS row CREATE (p:Person) SET p = row", corpus.people),
            "companies": self.db.write_batches("UNWIND $rows AS row CREATE (c:Company) SET c = row", companies),
            "schools": self.db.write_batches("UNWIND $rows AS row CREATE (s:School) SET s = row",
                                             corpus.schools.values()),
            "worked_at": self.db.write_batches(
                "UNWIND $rows AS row MATCH (p:Person {id: row.person_id}) MATCH (c:Company {key: row.company_key}) "
                "CREATE (p)-[w:WORKED_AT]->(c) SET w = row, w.person_id = null, w.company_key = null",
                corpus.positions),
            "studied_at": self.db.write_batches(
                "UNWIND $rows AS row MATCH (p:Person {id: row.person_id}) MATCH (s:School {key: row.school_key}) "
                "CREATE (p)-[e:STUDIED_AT]->(s) SET e = row, e.person_id = null, e.school_key = null",
                corpus.education),
        }
        return counts


def _brief(params: dict[str, Any]) -> dict[str, Any]:
    """Query parameters for a debug trace, with long id lists cut short."""
    return {k: v[:20] + [f"... {len(v) - 20} more"] if isinstance(v, list) and len(v) > 20 else v
            for k, v in params.items()}
