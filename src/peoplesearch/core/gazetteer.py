"""In-memory name tables, one per node type that is looked up by name, for fast entity lookup at query time.

Built once at ingest from the graph data and saved as JSON next to the text index, so the API process
can resolve "google" -> node keys in microseconds without a database round trip. Which node types have
names, which properties hold them and how they are normalised comes from the graph model and names.toml.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from rapidfuzz import fuzz, process

from .graph_model import GraphModel
from .names import Names, compact


@dataclass
class Gazetteer:
    # node type -> name -> [(key, popularity)], most popular first. Popularity = number of relationships.
    tables: dict[str, dict[str, list[tuple[str, int]]]] = field(default_factory=dict)

    def lookup(self, node_type: str, key: str, fuzzy: bool = False) -> list[str]:
        """Keys of the nodes named ``key`` (already normalised with the node type's rules)."""
        table = self.tables.get(node_type, {})
        if not key:
            return []
        hits = table.get(key) or table.get(compact(key))
        if not hits and fuzzy and len(key) >= 4:
            # Typos and spacing; high cutoff because a wrong entity is worse than none.
            match = process.extractOne(key, table.keys(), scorer=fuzz.ratio, score_cutoff=90)
            hits = table.get(match[0]) if match else None
        return [k for k, _ in hits or []]

    # ---- build / persist ----

    @classmethod
    def build(cls, data, model: GraphModel, names: Names) -> "Gazetteer":
        """``data`` is a ``core.ingest.mapping.GraphData``."""
        degree: Counter = Counter()
        for rel_name, rows in data.links.items():
            rel = model.relationships[rel_name]
            for r in rows:
                degree[(rel.source, r["_from"])] += 1
                degree[(rel.target, r["_to"])] += 1
        tables = {}
        for name, node in model.nodes.items():
            if not node.names:
                continue
            rules = names.normalizer(node.name_rules)
            table: dict[str, dict[str, int]] = defaultdict(dict)
            for key, row in data.nodes.get(name, {}).items():
                # Result records (not stubs) win ties over records that only exist for joins.
                pop = degree[(name, key)] + (1 if node.results_where and row.get(node.results_where) else 0)
                found: set[str] = set()
                for prop in node.names:
                    value = row.get(prop.removesuffix("[]"))
                    for v in (value if isinstance(value, list) else [value]):
                        if isinstance(v, str) and v:
                            found |= rules.aliases(v) if rules.alias_rules else {v}
                for alias in found:
                    table[alias][key] = pop
                    if node.compact_names:
                        table[compact(alias)][key] = pop
            tables[name] = {k: sorted(v.items(), key=lambda kv: -kv[1]) for k, v in table.items()}
        return cls(tables)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"tables": self.tables}))

    @classmethod
    def load(cls, path: Path) -> "Gazetteer":
        if not path.exists():
            return cls()
        d = json.loads(path.read_text())
        return cls({t: {k: [tuple(x) for x in v] for k, v in table.items()} for t, table in d.get("tables", {}).items()})
