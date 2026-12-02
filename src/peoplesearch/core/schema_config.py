"""Loads a domain's entity types and field catalog from a TOML file, so the schema is data, not code.

Top-level keys: ``default_target``; ``[entities.<name>]`` with ``description``, ``collection`` and
optional ``text_where`` / ``temporal_where`` / ``chunk_links``; ``[[fields]]``, each with the attributes of
``core.catalog.FieldSpec`` (enums by value, ``expansion`` as an inline table, ``links`` naming an entity type)
and, for graph fields, a ``graph`` mapping; ``[graph]`` (see ``core.graph_model``) and ``[cards]`` (see
``core.cards``).
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from typing import Any

from .catalog import Backend, Expansion, FieldCatalog, FieldKind, FieldSpec
from .domain import EntitySpec
from .graph_model import GraphModel
from .plan import Op


@dataclass(frozen=True)
class Schema:
    default_target: str
    entities: dict[str, EntitySpec]
    catalog: FieldCatalog
    graph: GraphModel
    cards: dict[str, Any]

    @classmethod
    def load(cls, path: Path) -> "Schema":
        data = tomllib.loads(path.read_text())
        entities = {
            name: EntitySpec(name, e["description"], e["collection"], text_where=e.get("text_where"),
                             temporal_where=dict(e.get("temporal_where", {})),
                             chunk_links=dict(e.get("chunk_links", {})))
            for name, e in data["entities"].items()
        }
        catalog = FieldCatalog.of(*(_field(f, entities) for f in data["fields"]))
        default = data.get("default_target") or next(iter(entities))
        if default not in entities:
            raise ValueError(f"default_target {default!r} is not an entity type")
        graph = GraphModel.from_config(data.get("graph", {}), data["fields"])
        for f in catalog:
            if f.backend is not Backend.TEXT and f.backend is not Backend.EXPAND and graph.get(f.name) is None:
                raise ValueError(f"graph field {f.name!r} has no graph mapping")
        return cls(default, entities, catalog, graph, data.get("cards", {}))


def _field(f: dict, entities: dict[str, EntitySpec]) -> FieldSpec:
    targets = tuple(f["targets"])
    unknown = [t for t in targets if t not in entities]
    if unknown:
        raise ValueError(f"field {f['name']!r} targets unknown entity types {unknown}")
    expansion = f.get("expansion")
    return FieldSpec(
        name=f["name"],
        backend=Backend(f["backend"]),
        description=f["description"],
        ops=tuple(Op(o) for o in f["ops"]),
        targets=targets,
        scope=f.get("scope"),
        temporal=bool(f.get("temporal", False)),
        allowed_values=tuple(f["allowed_values"]) if f.get("allowed_values") else None,
        expansion=Expansion(expansion["collection"], dict(expansion["rewrite_to"]), expansion.get("top_n", 25))
        if expansion else None,
        example=f.get("example"),
        kind=FieldKind(f.get("kind", "text")),
        vocab=f.get("vocab"),
        links=_links(f, entities),
    )


def _links(f: dict, entities: dict[str, EntitySpec]) -> str | None:
    links = f.get("links")
    if links is not None and links not in entities:
        raise ValueError(f"field {f['name']!r} links unknown entity type {links!r}")
    return links
