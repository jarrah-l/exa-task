"""The graph model of a domain, read from the ``[graph]`` table and the fields' ``graph`` tables of its schema.

It says which node types and relationships exist, which relationship each scope walks, and how every
graph field is tested. The Cypher compiler, the graph loader, the gazetteer and the ingest statistics
all read this; none of them knows a field, label or property by name.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class NodeType:
    name: str
    label: str
    key: str  # unique id property
    # Properties a name lookup matches; "x[]" marks a list property. Empty: not looked up by name.
    names: tuple[str, ...] = ()
    name_rules: str | None = None  # the names.toml rule set that normalises its names
    compact_names: bool = False  # also index each name without spaces ("service now" -> "servicenow")
    # Properties an unresolved name is compared with in a graph query (default: ``names``), already normal.
    name_match: tuple[str, ...] = ()
    prior: str | None = None  # query-independent tie-break property
    results_where: str | None = None  # boolean property: only these nodes are results
    count_by: str | None = None  # property counted distinct when counting these nodes (default: the node)
    indexes: tuple[str, ...] = ()
    display: tuple[str, ...] = ()  # properties returned to callers for display

    @property
    def name_property(self) -> str:
        """The property naming a node for people: the first of ``display``, else the key."""
        return self.display[0] if self.display else self.key


@dataclass(frozen=True)
class Relationship:
    name: str
    type: str
    source: str  # node type it starts at
    target: str  # node type it ends at
    current: str | None = None  # boolean property: the relationship holds now
    evidence: dict[str, str] = field(default_factory=dict)  # title / from / to -> property


@dataclass(frozen=True)
class Scope:
    """A relationship walked from a target entity; fields sharing a scope describe one such record."""

    name: str
    relationship: Relationship
    reverse: bool = False
    count_label: str = "records"

    @property
    def near(self) -> str:
        return self.relationship.target if self.reverse else self.relationship.source

    @property
    def far(self) -> str:
        return self.relationship.source if self.reverse else self.relationship.target


@dataclass(frozen=True)
class FieldMapping:
    """How one field is tested in the graph (see the comment above the fields in a schema file)."""

    on: str = "node"  # node | link | far
    prop: str | None = None  # "property" in config
    match: str | None = None  # entity | in | words | contains | range | values
    scale: float = 1
    show: str | None = None
    format: str | None = None  # "money": shown as $1.2B / $30M
    evidence: str | None = None  # evidence text template, "{value}" standing for the shown value
    unresolved: tuple["FieldMapping", ...] = ()
    # Shorthand fields: a constraint on ``via`` with a nested plan made of ``where`` (raw constraints).
    via: str | None = None
    temporal: str | None = None
    where: tuple[dict[str, Any], ...] = ()

    @property
    def shown(self) -> str | None:
        return self.show or self.prop

    def value_field(self) -> str | None:
        """For a shorthand: the field of the nested constraint that receives this constraint's value."""
        return next((w["field"] for w in self.where if w.get("value") == "$value"), None)


@dataclass(frozen=True)
class GraphModel:
    nodes: dict[str, NodeType]
    relationships: dict[str, Relationship]
    scopes: dict[str, Scope]
    fields: dict[str, FieldMapping]  # graph field name -> mapping

    @classmethod
    def from_config(cls, graph: dict[str, Any], fields: list[dict[str, Any]]) -> "GraphModel":
        nodes = {name: NodeType(name, n["label"], n["key"], tuple(n.get("names", ())), n.get("name_rules"),
                                n.get("compact_names", False), tuple(n.get("name_match", n.get("names", ()))),
                                n.get("prior"), n.get("results_where"), n.get("count_by"),
                                tuple(n.get("indexes", ())), tuple(n.get("display", ())))
                 for name, n in graph.get("nodes", {}).items()}
        relationships = {}
        for name, r in graph.get("relationships", {}).items():
            for end in (r["from"], r["to"]):
                if end not in nodes:
                    raise ValueError(f"relationship {name!r} names unknown node type {end!r}")
            relationships[name] = Relationship(name, r["type"], r["from"], r["to"], r.get("current"),
                                               dict(r.get("evidence", {})))
        scopes = {name: Scope(name, relationships[s["relationship"]], bool(s.get("reverse", False)),
                              s.get("count_label", "records"))
                  for name, s in graph.get("scopes", {}).items()}
        mappings = {f["name"]: _mapping(f["graph"]) for f in fields if "graph" in f}
        return cls(nodes, relationships, scopes, mappings)

    def get(self, field_name: str) -> FieldMapping | None:
        return self.fields.get(field_name)

    def node_of(self, field_name: str, scope: str | None, target: str) -> str | None:
        """The node type a field's ``on`` points at, for a constraint on ``target``."""
        m = self.fields.get(field_name)
        if m is None or m.via:
            return None
        if m.on == "node" or scope is None:
            return target
        return self.scopes[scope].far if m.on == "far" else None


def _mapping(m: dict[str, Any]) -> FieldMapping:
    return FieldMapping(
        on=m.get("on", "node"), prop=m.get("property"), match=m.get("match"), scale=m.get("scale", 1),
        show=m.get("show"), format=m.get("format"), evidence=m.get("evidence"),
        unresolved=tuple(_mapping(u) for u in m.get("unresolved", ())),
        via=m.get("via"), temporal=m.get("temporal"), where=tuple(m.get("where", ())))
