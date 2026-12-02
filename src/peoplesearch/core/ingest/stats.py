"""What the data looks like, per field, measured at ingest from the graph data and the field mappings.

- coverage: the share of each entity type with a value for a field on the entity itself. Strict filters
  silently drop entities with no value ("revenue > $10M" can never match unknown revenue); the pipeline
  says so in its notes.
- field stats: value counts of closed fields and the spread of number fields, shown to the query parser.
- vocabulary carriers: the value lists of tag fields, which value vocabularies are built from.

Which records back a field follows from its mapping (the entity, its relationship rows, or the node at the
far end), so nothing here names a field.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from ..catalog import FieldCatalog, FieldKind
from ..graph_model import GraphModel
from .mapping import GraphData

COVERAGE_FILE = "coverage.json"
STATS_FILE = "field_stats.json"
_PERCENTILES = (10, 25, 50, 75, 90)


def _records(field: str, target: str, catalog: FieldCatalog, model: GraphModel, data: GraphData) -> list[dict] | None:
    """The records a field's property lives on: target nodes, relationship rows, or far nodes."""
    spec, m = catalog.get(field), model.get(field)
    if m is None or m.via or m.prop is None:
        return None
    scope = model.scopes[spec.scope] if spec.scope else None
    if m.on == "link" and scope is not None:
        return data.links.get(scope.relationship.name, [])
    node_type = model.node_of(field, spec.scope, target)
    return list(data.nodes.get(node_type, {}).values()) if node_type else None


def coverage(data: GraphData, catalog: FieldCatalog, model: GraphModel) -> dict[tuple[str, str], float]:
    out = {}
    for spec in catalog:
        m = model.get(spec.name)
        if m is None or m.via or m.on != "node" or m.prop is None or m.match == "entity":
            continue
        for target in spec.targets:
            node = model.nodes.get(target)
            if node is None:
                continue
            rows = [r for r in data.nodes.get(target, {}).values() if not node.results_where or r.get(node.results_where)]
            if rows:
                share = sum(1 for r in rows if r.get(m.prop) not in (None, "", [])) / len(rows)
                out[(target, spec.name)] = round(share, 3)
    return out


def field_stats(data: GraphData, catalog: FieldCatalog, model: GraphModel) -> dict[str, dict]:
    """Per field: value counts for closed fields; count, min, max and p10..p90 for number fields."""
    stats: dict[str, dict] = {}
    for spec in catalog:
        if spec.kind not in (FieldKind.CLOSED, FieldKind.NUMBER):
            continue
        records = _records(spec.name, spec.targets[0], catalog, model, data)
        if not records:
            continue
        m = model.get(spec.name)
        if spec.kind is FieldKind.CLOSED:
            counts = Counter(r[m.prop] for r in records if r.get(m.prop))
            stats[spec.name] = {"values": dict(counts.most_common())}
            continue
        numbers = sorted(r[m.prop] / m.scale for r in records if r.get(m.prop) is not None)
        if numbers:
            stats[spec.name] = {"count": len(numbers), "min": _round(numbers[0]), "max": _round(numbers[-1]),
                                **{f"p{q}": _round(_percentile(numbers, q)) for q in _PERCENTILES}}
    return stats


def vocabulary_carriers(data: GraphData, catalog: FieldCatalog, model: GraphModel) -> dict[str, list[list[str]]]:
    """Vocabulary name -> the value lists of the records carrying it (counts and co-occurrence come from these)."""
    out: dict[str, list[list[str]]] = {}
    for spec in catalog:
        if spec.kind is not FieldKind.TAGS or not spec.vocab or spec.vocab in out:
            continue
        records = _records(spec.name, spec.targets[0], catalog, model, data)
        if records is not None:
            out[spec.vocab] = [r.get(model.get(spec.name).prop) or [] for r in records]
    return out


def _percentile(sorted_numbers: list[float], q: int) -> float:
    return sorted_numbers[round((len(sorted_numbers) - 1) * q / 100)]


def _round(x: float) -> float | int:
    return int(x) if x == int(x) else round(x, 1)


def save_coverage(cov: dict[tuple[str, str], float], index_dir: Path) -> None:
    (index_dir / COVERAGE_FILE).write_text(json.dumps({f"{e}.{f}": v for (e, f), v in cov.items()}, indent=2))


def load_coverage(index_dir: Path) -> dict[tuple[str, str], float]:
    path = index_dir / COVERAGE_FILE
    if not path.exists():
        return {}
    return {tuple(k.split(".", 1)): v for k, v in json.loads(path.read_text()).items()}


def save_stats(stats: dict[str, Any], index_dir: Path) -> None:
    (index_dir / STATS_FILE).write_text(json.dumps(stats, indent=1))


def load_stats(index_dir: Path) -> dict[str, dict]:
    path = index_dir / STATS_FILE
    return json.loads(path.read_text()) if path.exists() else {}
