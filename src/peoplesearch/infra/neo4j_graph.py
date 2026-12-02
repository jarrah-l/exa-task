"""``GraphStore`` on Neo4j for any graph model: bulk load, constraint search, display fields and cards."""

from __future__ import annotations

from typing import Any, Sequence

from peoplesearch.core import trace
from peoplesearch.core.cards import Cards
from peoplesearch.core.catalog import FieldCatalog
from peoplesearch.core.graph_model import GraphModel
from peoplesearch.core.ingest.mapping import GraphData
from peoplesearch.core.interfaces import GraphHit
from peoplesearch.core.names import Names
from peoplesearch.core.plan import Constraint
from peoplesearch.core.results import Evidence

from .cypher import CypherCompiler
from .neo4j_client import Neo4jClient


class Neo4jGraph:
    def __init__(self, client: Neo4jClient | None, model: GraphModel, catalog: FieldCatalog, names: Names,
                 cards: Cards = Cards()):
        self.db = client
        self.model = model
        self.catalog = catalog
        self.compiler = CypherCompiler(model, catalog, names)
        self.card_specs = cards

    # ---- read ----

    def bound_on_link(self, c: Constraint) -> list[Constraint]:
        return self.compiler.bound_on_link(c)

    def inlines(self, c: Constraint) -> bool:
        return self.compiler.inlines(c)

    def find(self, target: str, constraints: Sequence[Constraint], limit: int) -> list[GraphHit]:
        q = self.compiler.compile(target, constraints, limit)
        trace.record("graph.cypher", cypher=q.cypher, params=_brief(q.params))
        counted = self.compiler.counted(constraints)
        hits = []
        for row in self.db.read(q.cypher, **q.params):
            ev = []
            for g, matches in zip(q.groups, row["groups"]):
                fields = ", ".join(sorted({c.field for c in g.constraints}))
                for m in matches:
                    via = "; ".join(m.get("via") or [])
                    ev.append(Evidence(kind="graph", field=fields,
                                       text=f"{m['title'] or '?'} @ {m['org']} ({_span(m)})"
                                            + (f" <- {via}" if via else "")))
            ev += self._fact_evidence(constraints, row["facts"] or {})
            for link, c in zip(row.get("chain") or [], q.chained):
                if link and link.get("via"):
                    ev.append(Evidence(kind="graph", field=c.field, text=f"{link['n']} linked: " + "; ".join(link["via"])))
            count = row.get("count_")
            if counted is not None:
                ev.insert(0, self._count_evidence(counted, count, row["examples"]))
            hits.append(GraphHit(row["id"], ev, row["soft"], row["prior"] or 0.0, count=count))
        return hits

    def _fact_evidence(self, constraints: Sequence[Constraint], facts: dict[str, Any]) -> list[Evidence]:
        out = []
        for name in dict.fromkeys(c.field for c in constraints):
            m = self.model.get(name)
            if m is None or m.via or m.on != "node" or m.match == "entity":
                continue
            value = facts.get(m.shown)
            if value is None:
                continue
            if m.format == "money":
                value = _money(value)
            elif m.match == "range" and m.scale != 1:
                value = f"{value / m.scale:.0f}"
            text = m.evidence.format(value=value) if m.evidence else f"{name.replace('_', ' ')}: {value}"
            out.append(Evidence(kind="graph", field=name, text=text))
        return out

    def _count_evidence(self, c: Constraint, n: int, examples: list[str]) -> Evidence:
        """E.g. "5 current employees matching staff past employer: Meta (e.g. A, B, C)"."""
        scope = self.compiler.scope_of(c)
        values = ", ".join(map(str, c.value)) if isinstance(c.value, list) else str(c.value)
        if c.where is not None:
            values = "; ".join(x.describe() for x in c.where.constraints)
        names = ", ".join(x for x in examples if x)
        return Evidence(kind="graph", field=c.field,
                        text=f"{n} {scope.count_label} matching {c.field.replace('_', ' ')}: {values}"
                             + (f" (e.g. {names})" if names else ""))

    def describe(self, target: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        if not ids:
            return {}
        node = self.model.nodes[target]
        props = ", ".join(f".{p}" for p in node.display)
        rows = self.db.read(f"MATCH (n:{node.label}) WHERE n.{node.key} IN $ids "
                            f"RETURN n.{node.key} AS id, n{{{props}}} AS card", ids=list(ids))
        return {r["id"]: r["card"] for r in rows}

    def cards(self, target: str, ids: Sequence[str]) -> dict[str, str]:
        """One evidence card per id (see ``core.cards``), fetched in a single query."""
        spec = self.card_specs.by_entity.get(target)
        if not ids or spec is None:
            return {}
        node = self.model.nodes[target]
        lines = [f"MATCH (n:{node.label}) WHERE n.{node.key} IN $ids"]
        carried = []
        for i, related in enumerate(spec.related):
            scope = self.model.scopes[related.scope]
            pattern = self.compiler.pattern(scope, "n", f"r{i}", f"o{i}")
            lines.append(f"OPTIONAL MATCH {pattern}")
            lines.append(f"WITH n{''.join(', ' + x for x in carried)}, "
                         f"collect({{link: properties(r{i}), far: properties(o{i})}}) AS rel{i}")
            carried.append(f"rel{i}")
        lines.append(f"RETURN n.{node.key} AS id, properties(n) AS node"
                     + "".join(f", {x}" for x in carried))
        out = {}
        for row in self.db.read("\n".join(lines), ids=list(ids)):
            related = {}
            for i, r in enumerate(spec.related):
                current = self.model.scopes[r.scope].relationship.current
                related[r.scope] = [{**x["far"], **x["link"], "_current": bool(current and x["link"].get(current))}
                                    for x in row[f"rel{i}"] if x["link"] is not None]
            out[row["id"]] = spec.render(row["node"], related)
        return out

    # ---- write ----

    def load(self, data: GraphData) -> dict[str, int]:
        self.db.run_autocommit("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS")
        for node in self.model.nodes.values():
            self.db.write(f"CREATE CONSTRAINT {node.name}_{node.key} IF NOT EXISTS "
                          f"FOR (n:{node.label}) REQUIRE n.{node.key} IS UNIQUE")
            for prop in node.indexes:
                self.db.write(f"CREATE INDEX {node.name}_{prop} IF NOT EXISTS FOR (n:{node.label}) ON (n.{prop})")
        counts = {}
        for name, node in self.model.nodes.items():
            counts[name] = self.db.write_batches(f"UNWIND $rows AS row CREATE (n:{node.label}) SET n = row",
                                                 list(data.nodes.get(name, {}).values()))
        for name, rel in self.model.relationships.items():
            src, dst = self.model.nodes[rel.source], self.model.nodes[rel.target]
            counts[name] = self.db.write_batches(
                f"UNWIND $rows AS row MATCH (a:{src.label} {{{src.key}: row._from}}) "
                f"MATCH (b:{dst.label} {{{dst.key}: row._to}}) "
                f"CREATE (a)-[r:{rel.type}]->(b) SET r = row, r._from = null, r._to = null",
                data.links.get(name, []))
        return counts


def _span(g: dict) -> str:
    end = "present" if g.get("current") else (g.get("to") or "?")
    return f"{g.get('from') or '?'}–{end}"


def _money(x: float) -> str:
    return f"${x / 1e9:.1f}B" if x >= 1e9 else f"${x / 1e6:.0f}M" if x >= 1e6 else f"${x:,.0f}"


def _brief(params: dict[str, Any]) -> dict[str, Any]:
    """Query parameters for a debug trace, with long id lists cut short."""
    return {k: v[:20] + [f"... {len(v) - 20} more"] if isinstance(v, list) and len(v) > 20 else v
            for k, v in params.items()}
