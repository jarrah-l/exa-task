"""Compiles plan constraints into Cypher, for any graph model (``core.graph_model``).

Every field is tested the way its mapping says (``on`` the entity, its relationship or the node at the
other end; ``match`` entity / in / words / contains / range / values), so the compiler never names a
field, label or property.

Shape of a query for target type T:

    MATCH (n:T)-[r0:REL]->(o0:Other) WHERE <one related record>     one MATCH per group of scoped facts
    WITH n, collect(DISTINCT {...})[..2] AS g0 WHERE <facts on n>   evidence of the record that matched
    ...
    RETURN n.key AS id, ..., <soft matches>, <count> ORDER BY ...

Required facts in the same forward scope and time frame form a group that one related record must
satisfy (one job that is both at Google and senior). Facts reached through a relationship walked
backwards (a company's people) are each tested on their own: such a fact is a nested plan over the other
entity, which already groups that entity's facts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence

from peoplesearch.core.catalog import Backend, FieldCatalog, FieldKind, FieldSpec
from peoplesearch.core.graph_model import FieldMapping, GraphModel, NodeType, Scope
from peoplesearch.core.names import Names, fold
from peoplesearch.core.plan import Constraint, Op, QueryPlan, Temporal

NODE = "n"
# Example names given in count evidence.
COUNT_EXAMPLES = 3
EVIDENCE_PER_GROUP = 2


class Params:
    """Query parameters and fresh variable names for one statement."""

    def __init__(self) -> None:
        self.values: dict[str, Any] = {}
        self.names = 0
        # Uncorrelated ``CALL { ... RETURN collect(key) AS k }`` blocks that run before the main MATCH,
        # one per nested plan, and the list variables they bind (see ``CypherCompiler.precomputed``).
        self.preludes: list[str] = []
        self.lists: list[str] = []
        # Key list variable -> its evidence list [{key, n, via}]: per key, how many related records
        # qualified it and two of them, so results can show the whole chain and rank by link strength.
        self.evidence: dict[str, str] = {}
        # id(constraint) -> key list variable, for constraints compiled through a prelude.
        self.list_of: dict[int, str] = {}

    def carried(self) -> list[str]:
        """The preludes' variables, which every later WITH must carry on."""
        return self.lists + [self.evidence[x] for x in self.lists]

    def __call__(self, value: Any) -> str:
        name = f"p{len(self.values)}"
        self.values[name] = value
        return f"${name}"

    def var(self, prefix: str) -> str:
        """A fresh Cypher variable name, so nested subqueries never capture an outer variable."""
        self.names += 1
        return f"{prefix}_{self.names}"


@dataclass(frozen=True)
class Ctx:
    """The Cypher variables in scope for one constraint: the entity, and for a scoped field the
    relationship and the node at its other end, with their node types."""

    node: str
    node_type: str
    scope: Scope | None = None
    link: str | None = None
    far: str | None = None

    def var(self, on: str) -> str | None:
        return {"node": self.node, "link": self.link, "far": self.far}[on]

    def type_of(self, on: str) -> str | None:
        if on == "node":
            return self.node_type
        return self.scope.far if self.scope is not None and on == "far" else None


@dataclass
class Group:
    """Hard constraints that must hold on one related record (one job, one degree)."""

    scope: str
    temporal: Temporal
    constraints: list[Constraint] = field(default_factory=list)


@dataclass
class Compiled:
    cypher: str
    params: dict[str, Any]
    groups: list[Group]
    facts: list[str]  # node properties returned as "facts" for evidence
    chained: list[Constraint] = field(default_factory=list)  # the constraints behind each "chain" entry


class CypherCompiler:
    def __init__(self, model: GraphModel, catalog: FieldCatalog, names: Names):
        self.model = model
        self.catalog = catalog
        self.names = names

    # ------------------------------------------------------------------ helpers

    def spec(self, c: Constraint) -> FieldSpec | None:
        return self.catalog.get(c.field)

    def scope_of(self, c: Constraint) -> Scope | None:
        spec = self.spec(c)
        return self.model.scopes[spec.scope] if spec is not None and spec.scope else None

    def node(self, name: str) -> NodeType:
        return self.model.nodes[name]

    def pattern(self, scope: Scope, near: str, link: str, far: str, label_near: bool = False) -> str:
        rel = scope.relationship
        near_part = f"({near}:{self.node(scope.near).label})" if label_near else f"({near})"
        arrow = f"<-[{link}:{rel.type}]-" if scope.reverse else f"-[{link}:{rel.type}]->"
        return f"{near_part}{arrow}({far}:{self.node(scope.far).label})"

    def temporal(self, t: Temporal, ctx: Ctx, P: Params) -> str | None:
        current = ctx.scope.relationship.current if ctx.scope is not None else None
        if ctx.link is None or current is None or t is Temporal.ANY:
            return None
        if t is Temporal.CURRENT:
            return f"{ctx.link}.{current}"
        if t is Temporal.PAST:
            return f"NOT {ctx.link}.{current}"
        # FORMER: held it before and holds no current one with the same counterpart now.
        rel, x = ctx.scope.relationship, P.var("x")
        src, dst = (ctx.far, ctx.node) if ctx.scope.reverse else (ctx.node, ctx.far)
        return (f"NOT {ctx.link}.{current} AND NOT EXISTS {{ MATCH ({src})-[{x}:{rel.type}]->({dst}) "
                f"WHERE {x}.{current} }}")

    # ------------------------------------------------------------------ shorthands and links

    def expand(self, c: Constraint) -> Constraint:
        """A shorthand field's constraint as the nested plan it stands for (see FieldMapping.via)."""
        m = self.model.get(c.field)
        if m is None or not m.via:
            return c
        inner = []
        for w in m.where:
            own = w.get("value") == "$value"
            inner.append(Constraint(field=w["field"], op=Op(w.get("op", "in")), value=c.value if own else w["value"],
                                    resolved=c.resolved if own else None,
                                    temporal=Temporal(w.get("temporal", "any"))))
        via = self.catalog.get(m.via)
        return Constraint(field=m.via, op=Op.WHERE, value=[], temporal=Temporal(m.temporal or "any"),
                          where=QueryPlan(query="", target=via.links, constraints=inner),
                          required=c.required, negate=c.negate, aggregate=c.aggregate)

    def bound_on_link(self, c: Constraint) -> list[Constraint]:
        """The nested plan's facts that describe the relationship *linking* it to the outer entity.

        For a company's people, job facts (seniority, function...) that are not tied to an employer of their
        own describe the role at this company: "companies founded by ex-Googlers" is a Founder job here plus
        a former job at Google. A fact shares the time frame of a nested link only when the plan gives both
        the same explicit temporal ("a former Airbnb product manager"). These are checked on the linking
        relationship, not when the nested plan runs.
        """
        scope = self.scope_of(c)
        if c.where is None or scope is None:
            return []
        same = []
        for ic in c.where.constraints:
            inner_scope, m, spec = self.scope_of(ic), self.model.get(ic.field), self.spec(ic)
            if (ic.required and not ic.negate and inner_scope is not None and m is not None and not m.via
                    and inner_scope.relationship is scope.relationship):
                same.append((ic, spec))
        anchored = {ic.temporal for ic, spec in same if spec.links}
        return [ic for ic, spec in same if not spec.links and spec.kind is not FieldKind.TEXT
                and (ic.temporal is Temporal.ANY or ic.temporal not in anchored)]

    def inlines(self, c: Constraint) -> bool:
        """Whether a nested plan can be compiled into the outer query (all graph, no text search);
        otherwise the pipeline executes it first and passes its ids. Soft text facts count too: inlining
        would drop them ("companies founded by ex-Google engineers" must still look at "engineer")."""
        return c.where is not None and not c.where.text_query and all(
            (spec := self.catalog.get(x.field)) is not None and spec.backend is Backend.GRAPH
            and (x.where is None or x.resolved is not None or self.inlines(x))
            for x in c.where.constraints)

    def anchored(self, c: Constraint) -> bool:
        """Whether a hard constraint names specific entities (by name, or as a nested plan's collected
        keys), so a query can start from an index seek on them."""
        m = self.model.get(c.field)
        names_entities = m is not None and (m.via or m.match == "entity" or bool(self.spec(c).links))
        return names_entities and (bool(c.resolved) or c.where is not None or bool(m.via)) and c.required \
            and not c.negate

    def link_match(self, c: Constraint, near: str, near_type: str, P: Params, far: str = "",
                   via: list[str] | None = None) -> tuple[str, str]:
        """Pattern and condition linking ``near`` to a related record satisfying ``c``, for a field reached
        through a relationship walked backwards. ``far`` names the related node, for counting it. ``via``,
        if given, receives a Cypher string expression describing that record, for evidence."""
        c = self.expand(c)
        scope = self.scope_of(c)
        link, far = P.var("r"), far or P.var("o")
        # The related record seen from its own side: the same relationship walked forwards.
        ctx = Ctx(node=far, node_type=scope.far, scope=_forward(scope), link=link, far=near)
        spec, m = self.spec(c), self.model.get(c.field)
        hop = ""
        if spec.links or m.match == "entity":
            bound = self.bound_on_link(c)
            inner = None
            far_node = self.node(scope.far)
            if c.resolved is not None:
                conds = [f"{far}.{far_node.key} IN {P(c.resolved)}"]
                described = ""
            elif c.where is not None:
                rest = [x for x in c.where.constraints if not any(x is b for b in bound)]
                g = self._one_record(rest)
                if g is not None:
                    # The rest is one related record of the far node naming entities ("used to work at X"):
                    # walk one more hop from there instead of collecting the far nodes in a prelude.
                    iscope = self.model.scopes[g.scope]
                    ictx = Ctx(far, scope.far, iscope, P.var("r"), P.var("o"))
                    hop = self.pattern(iscope, far, ictx.link, ictx.far)[len(f"({far})"):]
                    conds = [x for x in [self.temporal(g.temporal, ictx, P)] + [self.cond(x, ictx, P) for x in rest] if x]
                    # Named by the far node alone, so one person counts once however many such records.
                    described = f" + ' <- ' + {ictx.far}.{self.node(iscope.far).name_property}"
                else:
                    inner = self.precomputed(scope.far, rest, P) if rest else None
                    conds = [f"{far}.{far_node.key} IN {inner}"] if inner else []
                    described = self._chain(inner, f"{far}.{far_node.key}", P)
            else:
                conds = [self.match_entity(c, far, scope.far, P)]
                described = ""
            if via is not None:
                via.append(f"{far}.{far_node.name_property} + coalesce(', ' + {self._title(ctx)}, ''){described}")
            for ic in bound:
                conds += [x for x in (self.temporal(ic.temporal, ctx, P), self.cond(ic, ctx, P)) if x]
            conds += self._elsewhere(c, scope, near, P)
        else:  # a plain fact on the related record: ``on`` is relative to the target (far = the related node)
            conds = [self.test(m, c, {"node": near, "link": link, "far": far}[m.on], P)]
        conds += [x for x in [self.temporal(c.temporal, ctx, P)] if x]
        return self.pattern(scope, near, link, far) + hop, " AND ".join(conds) or "true"

    def _one_record(self, constraints: Sequence[Constraint]) -> Group | None:
        """The constraints as one group about a single related record that names entities, if they are."""
        if not constraints or not all(c.required and not c.negate and self._grouped(c)
                                      and self.spec(c).kind is not FieldKind.TEXT for c in constraints):
            return None
        groups = group(list(constraints), self._scope_name)
        if len(groups) != 1 or not any(self.anchored(c) for c in groups[0].constraints):
            return None
        return groups[0]

    def _record(self, ctx: Ctx) -> str:
        """Cypher describing a related record for evidence: "title @ name", or the name alone."""
        return f"coalesce({self._title(ctx)} + ' @ ', '') + {ctx.far}.{self.node(ctx.scope.far).name_property}"

    def _elsewhere(self, c: Constraint, scope: Scope, near: str, P: Params) -> list[str]:
        """Keep the linking node apart from the nodes the nested plan's own records point at, over the
        same relationship.

        "Startups founded by ex-Chime people" links a company to someone whose *other* job was at Chime;
        without this, Chime links to itself through any of its own staff (the same job read twice).
        """
        out = []
        key = self.node(scope.near).key
        for ic in c.where.constraints if c.where is not None else []:
            inner = self.scope_of(ic)
            if not (ic.required and not ic.negate and inner is not None
                    and inner.relationship is scope.relationship and self.spec(ic).links == scope.near):
                continue
            if id(ic) in P.list_of:
                out.append(f"NOT {near}.{key} IN {P.list_of[id(ic)]}")
            elif ic.resolved:
                out.append(f"NOT {near}.{key} IN {P(ic.resolved)}")
        return out

    def _title(self, ctx: Ctx) -> str:
        """Cypher for the relationship's title property (a job title, a degree), or null."""
        prop = ctx.scope.relationship.evidence.get("title")
        return f"{ctx.link}.{prop}" if prop else "null"

    def _chain(self, keys: str | None, key_expr: str, P: Params) -> str:
        """Cypher appending the evidence of the nested match that qualified ``key_expr`` ("" if none)."""
        if keys is None:
            return ""
        return f" + coalesce(' <- ' + head([e IN {P.evidence[keys]} WHERE e.key = {key_expr} | e.via[0]]), '')"
    # ------------------------------------------------------------------ conditions

    def cond(self, c: Constraint, ctx: Ctx, P: Params) -> str:
        """The condition for ``c`` with the variables of ``ctx`` in scope."""
        m = self.model.get(c.field)
        if m is None:
            raise KeyError(f"field {c.field!r} has no graph mapping")
        if m.via:
            return self.cond(self.expand(c), ctx, P)
        scope = self.scope_of(c)
        if scope is not None and scope.reverse:
            pattern, where = self.link_match(c, ctx.node, ctx.node_type, P)
            return f"EXISTS {{ MATCH {pattern} WHERE {where} }}"
        var = ctx.var(m.on)
        if m.match == "entity":
            node_type = ctx.type_of(m.on)
            if c.where is not None and c.resolved is None:  # a structural nested plan, compiled in place
                keys = self.precomputed(node_type, c.where.constraints, P)
                P.list_of[id(c)] = keys
                return f"{var}.{self.node(node_type).key} IN {keys}"
            if c.resolved is not None:
                return f"{var}.{self.node(node_type).key} IN {P(c.resolved)}"
            return self.match_entity(c, var, node_type, P)
        return self.test(m, c, var, P)

    def precomputed(self, node_type: str, constraints: Sequence[Constraint], P: Params) -> str:
        """Compile a nested plan into a prelude that collects its matching keys once, and return the list
        variable. Keeps the whole multi-hop query one statement while letting the outer MATCH start from
        an index seek on those keys, instead of re-checking the nested pattern for every outer row.

        When the nested plan names entities ("used to work at X"), the prelude's own MATCH starts from them
        and walks out, rather than scanning every node of the type and testing each one.
        """
        node, var = self.node(node_type), P.var("n")
        match, first, rest, via = f"({var}:{node.label})", [], list(constraints), []
        # A fact about related records walked backwards (a company's people) that names entities.
        anchor = next((c for c in rest if not self._grouped(c) and self.scope_of(c) is not None
                       and self.scope_of(c).reverse and self.anchored(c)), None)
        if anchor is not None:
            pattern, where = self.link_match(anchor, var, node_type, P, via=via)
            match, first = pattern.replace(f"({var})", match, 1), [where]
            rest = [c for c in rest if c is not anchor]
        else:  # or a group of facts about one forward related record (one job) that names entities
            scoped = [c for c in rest if c.required and not c.negate and self._grouped(c)
                      and self.spec(c).kind is not FieldKind.TEXT]
            g = next((g for g in group(scoped, self._scope_name) if any(self.anchored(c) for c in g.constraints)),
                     None)
            if g is not None:
                scope = self.model.scopes[g.scope]
                ctx = Ctx(var, node_type, scope, P.var("r"), P.var("o"))
                match = self.pattern(scope, var, ctx.link, ctx.far, label_near=True)
                first = [x for x in [self.temporal(g.temporal, ctx, P)] + [self.cond(c, ctx, P) for c in g.constraints]
                         if x]
                rest = [c for c in rest if not any(c is x for x in g.constraints)]
                inner = next((P.list_of[id(c)] for c in g.constraints if id(c) in P.list_of), None)
                via.append(self._record(ctx) + self._chain(inner, f"{ctx.far}.{self.node(scope.far).key}", P))
        conds = first + self.entity_conds(node_type, rest, var, P)
        out, ev = P.var("k"), P.var("kv")
        # Earlier preludes (this plan's own nested plans) are imported so their lists can be used here.
        P.preludes.append(
            f"CALL ({', '.join(P.carried())}) {{ MATCH {match}" + (f" WHERE {' AND '.join(conds)}" if conds else "")
            + f" WITH {var}, collect(DISTINCT {via[0] if via else 'null'}) AS vias"
            + f" RETURN collect({var}.{node.key}) AS {out}, collect({{key: {var}.{node.key}, n: size(vias), via: vias[..2]}}) AS {ev} }}")
        P.lists.append(out)
        P.evidence[out] = ev
        return out

    def match_entity(self, c: Constraint, var: str, node_type: str, P: Params) -> str:
        """Unresolved names: compared with the node's name properties after the same normalisation."""
        node = self.node(node_type)
        rules = self.names.normalizer(node.name_rules)
        names = P([n for n in (rules.normalize(str(x)) for x in c.value) if n])
        tests = [f"any(a IN {var}.{p[:-2]} WHERE a IN {names})" if p.endswith("[]") else f"{var}.{p} IN {names}"
                 for p in node.name_match or (node.key,)]
        return tests[0] if len(tests) == 1 else f"({' OR '.join(tests)})"

    def test(self, m: FieldMapping, c: Constraint, var: str, P: Params, value: Any = None) -> str:
        value = c.value if value is None else value
        expr = f"{var}.{m.prop}"
        if m.match == "in":
            return f"{expr} IN {P(list(value))}"
        if m.match == "words":
            # Left-padded so 'engineer' matches 'engineering' but 'cto' does not match 'director'.
            return f"any(t IN {P(_terms(value))} WHERE {expr} CONTAINS (' ' + t))"
        if m.match == "contains":
            return f"any(t IN {P(_terms(value))} WHERE {expr} CONTAINS t)"
        if m.match == "range":
            lo, hi = (list(value) + [None, None])[:2]
            parts = [f"{expr} IS NOT NULL"]
            if lo is not None:
                parts.append(f"{expr} >= {P(lo * m.scale)}")
            if hi is not None:
                parts.append(f"{expr} <= {P(hi * m.scale)}")
            return " AND ".join(parts)
        if m.match == "values":
            if c.resolved:  # exact match on values resolved against the data's own vocabulary
                return f"any(t IN {expr} WHERE t IN {P(c.resolved)})"
            alternatives = [self.test(u, c, var, P, value) if u.match != "contains" else
                            f"any(t IN {P(_terms(value))} WHERE any(k IN {var}.{u.prop} WHERE k CONTAINS t))"
                            for u in m.unresolved]
            return f"({' OR '.join(alternatives)})" if alternatives else "false"
        raise ValueError(f"unknown match {m.match!r} for field {c.field!r}")

    def entity_conds(self, target: str, constraints: Sequence[Constraint], var: str, P: Params) -> list[str]:
        """Conditions on node ``var`` for a nested plan's graph constraints (hard ones and negations).

        Soft constraints and text-backed fields are left out: a nested plan with text is executed by the
        pipeline instead (see ``inlines``), and soft ones only rank, which a nested filter cannot do.
        """
        usable = [c for c in constraints if (c.required or c.negate) and self.model.get(c.field) is not None
                  and self.spec(c).kind is not FieldKind.TEXT]
        top = Ctx(var, target)
        hard = [c for c in usable if not c.negate]
        conds = [self.cond(c, top, P) for c in hard if not self._grouped(c)]
        groups = [(g.scope, g.temporal, g.constraints, False) for g in group([c for c in hard if self._grouped(c)],
                                                                            self._scope_name)]
        groups += [(self._scope_name(c), c.temporal, [c.model_copy(update={"negate": False})], True)
                   for c in usable if c.negate]
        for scope_name, temporal, cs, negate in groups:
            if scope_name is None or not self._grouped(cs[0]):
                cond = self.cond(cs[0], top, P)
                conds.append(f"NOT ({cond})" if negate else cond)
                continue
            scope = self.model.scopes[scope_name]
            ctx = Ctx(var, target, scope, P.var("r"), P.var("o"))
            where = [x for x in [self.temporal(temporal, ctx, P)] + [self.cond(c, ctx, P) for c in cs] if x]
            exists = (f"EXISTS {{ MATCH {self.pattern(scope, var, ctx.link, ctx.far)}"
                      + (f" WHERE {' AND '.join(where)}" if where else "") + " }")
            conds.append(f"NOT {exists}" if negate else exists)
        return conds

    def _scope_name(self, c: Constraint) -> str | None:
        spec = self.spec(c)
        return spec.scope if spec else None

    def _grouped(self, c: Constraint) -> bool:
        """Whether ``c`` joins a group of facts about one related record (a forward-walked scope)."""
        scope = self.scope_of(c)
        return scope is not None and not scope.reverse and not self.model.get(c.field).via

    def exists_one(self, c: Constraint, P: Params, i: int) -> str:
        """A single constraint as a condition on the target node (negations and soft constraints)."""
        target = self._target
        if not self._grouped(c):
            return self.cond(c, Ctx(NODE, target), P)
        scope = self.scope_of(c)
        ctx = Ctx(NODE, target, scope, f"r{i}", f"o{i}")
        conds = [x for x in (self.temporal(c.temporal, ctx, P), self.cond(c, ctx, P)) if x]
        return f"EXISTS {{ MATCH {self.pattern(scope, NODE, ctx.link, ctx.far)} WHERE {' AND '.join(conds)} }}"

    # ------------------------------------------------------------------ statements

    def counted(self, constraints: Sequence[Constraint]) -> Constraint | None:
        """The constraint to count related records for and rank by, if any (validation allows one)."""
        return next((c for c in constraints if c.aggregate and c.required and not c.negate and self.scope_of(c)), None)

    def compile(self, target: str, constraints: Sequence[Constraint], limit: int) -> Compiled:
        self._target = target
        node = self.node(target)
        P = Params()
        hard = [c for c in constraints if c.required and not c.negate]
        counted = self.counted(constraints)
        node_conds = [f"{NODE}.{node.results_where}"] if node.results_where else []
        chains, chained = [], []
        for c in hard:
            if self._grouped(c) or c is counted:
                continue
            scope = self.scope_of(c)
            if scope is not None and scope.reverse and self.anchored(c):
                # A fact about the entity's related records that names entities (a nested plan, named
                # schools or employers of its people): collect the qualifying keys (with how and how many)
                # once, walking out from the named entities, then filter on them. Checking it per entity
                # instead scans every entity's related records.
                keys = self.precomputed(target, [c], P)
                node_conds.append(f"{NODE}.{node.key} IN {keys}")
                chains.append(f"head([e IN {P.evidence[keys]} WHERE e.key = {NODE}.{node.key}])")
                chained.append(c)
            else:
                node_conds.append(self.cond(c, Ctx(NODE, target), P))
        groups = group([c for c in hard if self._grouped(c)], self._scope_name)

        n = len(groups)
        for c in (c for c in constraints if c.negate):
            node_conds.append("NOT " + _paren(self.exists_one(c.model_copy(update={"negate": False}), P, n)))
            n += 1
        soft = []
        for c in (c for c in constraints if not c.required and not c.negate):
            soft.append(f"CASE WHEN {self.exists_one(c, P, n)} THEN 1 ELSE 0 END")
            n += 1

        # Anchor the query on the most selective group (one naming specific entities), so Neo4j starts
        # from an index seek on those nodes instead of scanning every entity.
        # (Resolved value lists are not index seeks, so they don't anchor.)
        groups.sort(key=lambda g: not any((c.resolved or c.where is not None)
                                          and self.model.get(c.field).match == "entity" for c in g.constraints))
        lines: list[str] = []
        carried: list[str] = []
        count = ", count_, examples" if counted is not None else ""
        for i, g in enumerate(groups):
            scope = self.model.scopes[g.scope]
            ctx = Ctx(NODE, target, scope, f"r{i}", f"o{i}")
            conds = [x for x in [self.temporal(g.temporal, ctx, P)] + [self.cond(c, ctx, P) for c in g.constraints]
                     if x]
            pattern = self.pattern(scope, NODE, ctx.link, ctx.far, label_near=i == 0)
            lines.append(f"MATCH {pattern}" + (f" WHERE {' AND '.join(conds)}" if conds else ""))
            agg = self._count(ctx.far, scope.far) if counted in g.constraints else ""
            ev = self._evidence(scope, ctx)
            nested = next((P.list_of[id(c)] for c in g.constraints if id(c) in P.list_of), None)
            if nested:  # the related node qualified through a nested plan: say how, and how strongly
                link = f"head([e IN {P.evidence[nested]} WHERE e.key = {ctx.far}.{self.node(scope.far).key}])"
                ev = ev[:-1] + f", via: {link}.via, links: {link}.n}}"
            lines.append(f"WITH {NODE}{''.join(', ' + x for x in carried)}, "
                         f"collect(DISTINCT {ev})[..{EVIDENCE_PER_GROUP}] AS g{i}{agg}")
            if i == 0 and node_conds:
                lines.append("WHERE " + " AND ".join(node_conds))
            carried.append(f"g{i}")
            if agg:
                carried += ["count_", "examples"]
        if not groups:
            match = f"({NODE}:{node.label})"
            conds = list(node_conds)
            if counted is not None:  # matched, not merely tested, so it can be counted per entity
                far = P.var("o")
                pattern, where = self.link_match(counted, NODE, target, P, far=far)
                match = pattern.replace(f"({NODE})", match, 1)
                conds.append(where)
                lines.append(f"MATCH {match}" + (f" WHERE {' AND '.join(conds)}" if conds else ""))
                lines.append(f"WITH {NODE}{self._count(far, self.scope_of(self.expand(counted)).far)}")
                carried += ["count_", "examples"]
            else:
                lines.append(f"MATCH {match}" + (f" WHERE {' AND '.join(conds)}" if conds else ""))
        elif counted is not None and counted not in [c for g in groups for c in g.constraints]:
            far = P.var("o")
            pattern, where = self.link_match(counted, NODE, target, P, far=far)
            lines.append(f"MATCH {pattern} WHERE {where}")
            lines.append(f"WITH {NODE}{''.join(', ' + x for x in carried)}"
                         f"{self._count(far, self.scope_of(self.expand(counted)).far)}")
        group_vars = [x for x in carried if x.startswith("g")]
        facts = self._facts(constraints)
        lines.append(f"WITH {NODE}, [{', '.join(group_vars)}] AS groups{count}, {' + '.join(soft) or '0'} AS soft")
        prior = f"{NODE}.{node.prior}" if node.prior else "0.0"
        fact_map = f"{NODE}{{{', '.join('.' + f for f in facts)}}}" if facts else "{}"
        # With nested plans, more qualifying related records (more ex-Google founders) rank first, and ties
        # are broken by key so the order (and P@k) doesn't depend on the query plan.
        links = [f"reduce(t = 0, g IN groups | t + reduce(u = 0, j IN g | u + coalesce(j.links, 0)))"] if P.list_of else []
        links += [f"reduce(t = 0, e IN [{', '.join(chains)}] | t + coalesce(e.n, 0))"] if chains else []
        extra = (f", [{', '.join(chains)}] AS chain" if chains else "") + (f", {' + '.join(links)} AS links" if links else "")
        lines.append(f"RETURN {NODE}.{node.key} AS id, {prior} AS prior, {fact_map} AS facts, groups{count}, soft{extra} "
                     f"ORDER BY {'count_ DESC, ' if counted is not None else ''}soft DESC"
                     f"{', links DESC' if links else ''}, prior DESC{', id' if links else ''} LIMIT {P(limit)}")
        if P.preludes:  # run first; every WITH carries their lists on
            carry = "".join(", " + x for x in P.carried())
            lines = P.preludes + [f"WITH {NODE}{carry}{line[len('WITH ' + NODE):]}" if line.startswith(f"WITH {NODE}")
                                  else line for line in lines]
        return Compiled("\n".join(lines), P.values, groups, facts, chained)

    def _count(self, far: str, far_type: str) -> str:
        node = self.node(far_type)
        what = f"{far}.{node.count_by}" if node.count_by else far
        return (f", count(DISTINCT {what}) AS count_, "
                f"collect(DISTINCT {far}.{node.name_property})[..{COUNT_EXAMPLES}] AS examples")

    def _evidence(self, scope: Scope, ctx: Ctx) -> str:
        ev = scope.relationship.evidence
        current = scope.relationship.current
        parts = [f"title: {ctx.link}.{ev['title']}" if ev.get("title") else "title: null",
                 f"org: {ctx.far}.{self.node(scope.far).name_property}",
                 f"from: {ctx.link}.{ev['from']}" if ev.get("from") else "from: null",
                 f"to: {ctx.link}.{ev['to']}" if ev.get("to") else "to: null",
                 f"current: {ctx.link}.{current}" if current else "current: false"]
        return "{" + ", ".join(parts) + "}"

    def _facts(self, constraints: Sequence[Constraint]) -> list[str]:
        """Node properties shown as evidence for the plan's constraints on the entity itself."""
        out = []
        for c in constraints:
            m = self.model.get(c.field)
            if m is not None and not m.via and m.on == "node" and m.match != "entity" and m.shown:
                out.append(m.shown)
        return list(dict.fromkeys(out))


def _forward(scope: Scope) -> Scope:
    """The same relationship walked forwards (from its source node)."""
    return Scope(scope.name, scope.relationship, False, scope.count_label) if scope.reverse else scope


def _paren(cond: str) -> str:
    return cond if cond.startswith("EXISTS") else f"({cond})"


def _terms(value) -> list[str]:
    return [fold(v) for v in value if fold(str(v))]


def group(constraints: list[Constraint], scope_of) -> list[Group]:
    """Group scoped hard constraints by (scope, temporal).

    Constraints with temporal ANY join an existing group of the same scope, preferring the CURRENT one,
    so "engineers at Google (current)" constrains a single job instead of "currently at Google, and an
    engineer somewhere at some point".
    """
    groups: list[Group] = []
    deferred: list[Constraint] = []
    for c in constraints:
        if c.temporal is Temporal.ANY:
            deferred.append(c)
            continue
        g = next((g for g in groups if g.scope == scope_of(c) and g.temporal == c.temporal), None)
        if g is None:
            g = Group(scope_of(c), c.temporal)
            groups.append(g)
        g.constraints.append(c)
    for c in deferred:
        same = [g for g in groups if g.scope == scope_of(c)]
        g = next((g for g in same if g.temporal is Temporal.CURRENT), same[0] if same else None)
        if g is None:
            g = Group(scope_of(c), Temporal.ANY)
            groups.append(g)
        g.constraints.append(c)
    return groups
