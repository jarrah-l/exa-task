"""Keeps a phrase searched as text on the related record the graph matched.

For "sales leaders at Salesforce" the graph finds current Salesforce employees, and the role is then
ranked semantically over their chunks. Without this filter, someone who is a Salesforce engineer today
but was a sales director elsewhere would rank high. When the target's chunks carry the key of the node
at the far end of a scope (``EntitySpec.chunk_links``) and the query names a hard entity there for the
same time frame, only those chunks are searched.
"""

from __future__ import annotations

from typing import Callable, Sequence

from .catalog import FieldCatalog
from .domain import EntitySpec
from .graph_model import GraphModel
from .plan import Constraint

ScopedTextFilter = Callable[[str, str | None, Sequence[Constraint]], str | None]


def _sql_list(values: Sequence[str]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def scoped_text_filter(entities: dict[str, EntitySpec], model: GraphModel, catalog: FieldCatalog) -> ScopedTextFilter:
    def apply(target: str, text_temporal: str | None, graph: Sequence[Constraint]) -> str | None:
        entity = entities.get(target)
        if entity is None or not entity.chunk_links or text_temporal is None:
            return None
        for c in graph:
            spec, m = catalog.get(c.field), model.get(c.field)
            column = entity.chunk_links.get(spec.scope) if spec is not None and spec.scope else None
            if (column and m is not None and not m.via and m.on == "far" and m.match == "entity" and c.resolved
                    and c.required and not c.negate and c.temporal.value == text_temporal):
                return f"{column} IN ({_sql_list(c.resolved)})"
        return None

    return apply
