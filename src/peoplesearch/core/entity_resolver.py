"""Entity resolution: attach node keys to named values in a plan, and canonicalise places.

Runs after either parser, so the LLM only has to name things ("Google"), never know ids. Which fields
name entities, and of which node type, comes from the graph model: a field matched as ``entity``, a
shorthand whose value feeds such a field, or an exemplar searched in some entity type's collection.
"""

from __future__ import annotations

from .catalog import FieldCatalog, FieldKind
from .domain import EntitySpec
from .gazetteer import Gazetteer
from .graph_model import GraphModel
from .names import Names
from .plan import QueryPlan


class EntityResolver:
    def __init__(self, gazetteer: Gazetteer, model: GraphModel, catalog: FieldCatalog, names: Names,
                 entities: dict[str, EntitySpec]):
        self.gaz = gazetteer
        self.model = model
        self.catalog = catalog
        self.names = names
        self.by_collection = {e.collection: name for name, e in entities.items()}

    def node_type(self, field: str, target: str) -> str | None:
        """The node type a field's values name, for a plan on ``target`` (None if it names none)."""
        spec, m = self.catalog.get(field), self.model.get(field)
        if spec is None or m is None:
            return None
        if m.via:
            inner = m.value_field()
            return self.node_type(inner, self.catalog.get(m.via).links) if inner else None
        return self.model.node_of(field, spec.scope, target) if m.match == "entity" else None

    def lookup(self, node_type: str, name: str, fuzzy: bool = True) -> list[str]:
        rules = self.names.normalizer(self.model.nodes[node_type].name_rules)
        return self.gaz.lookup(node_type, rules.normalize(name), fuzzy)

    def resolve(self, plan: QueryPlan) -> QueryPlan:
        for c in plan.constraints:
            spec = self.catalog.get(c.field)
            if spec is None:
                continue
            node_type = self.node_type(c.field, plan.target)
            if node_type and c.resolved is None and c.where is None:
                keys: list[str] = []
                for name in c.value:
                    keys.extend(self.lookup(node_type, str(name)))
                if not keys:
                    # Alternate names the parser adds ("Facebook" for "Meta") often don't exist; only
                    # say so when none of the names is known.
                    plan.notes.append(f"{', '.join(map(str, c.value))}: not a known {c.field}; matching by name only")
                # Keep unresolved names on the constraint; the graph falls back to name matching.
                c.resolved = list(dict.fromkeys(keys)) or None
            elif (spec.kind is FieldKind.EXEMPLAR and spec.expansion and c.resolved is None
                  and isinstance(c.value, dict)):
                # Only a confident exact/near-exact hit; otherwise the name+description text is the seed.
                entity = self.by_collection.get(spec.expansion.collection)
                c.resolved = (self.lookup(entity, c.value.get("name", ""))[:1] or None) if entity else None
            elif spec.kind is FieldKind.PLACE and isinstance(c.value, list):
                c.value = self.names.canonical_places(c.value)
        return plan
