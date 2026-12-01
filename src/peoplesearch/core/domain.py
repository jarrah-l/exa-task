"""A ``Domain`` bundles everything corpus-specific the generic pipeline needs.

The core (routing, execution, ranking, LLM parsing) only talks to this bundle. Supporting a new
corpus, or new entity types, means writing a new domain package, not touching the core.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from .catalog import FieldCatalog
from .interfaces import GraphStore, QueryParser, Resolver, TextStore
from .plan import Constraint


@dataclass(frozen=True)
class EntitySpec:
    """A result entity type and where its searchable text lives."""

    name: str
    description: str  # used in the LLM prompt to pick the target type
    collection: str  # text collection whose hits identify entities of this type
    text_where: str | None = None  # extra filter on that collection (e.g. exclude stub records)


@dataclass
class Domain:
    name: str
    catalog: FieldCatalog
    entities: dict[str, EntitySpec]
    default_target: str
    graph: GraphStore
    text: TextStore
    rule_parser: QueryParser
    resolver: Resolver
    # Prompt material for the LLM parser: free-form guidance plus (query, plan-json) examples.
    llm_guidance: str = ""
    llm_examples: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    # Narrows text search to the records a scoped text constraint is about, e.g. only the current job
    # at the matched employer for "sales leaders at X". Called with (target, text constraints with a
    # scope, graph constraints); returns an extra filter for the target's text collection, or None.
    scoped_text_filter: Callable[[str, Sequence[Constraint], Sequence[Constraint]], str | None] | None = None

    def entity(self, name: str | None) -> EntitySpec:
        return self.entities.get(name or self.default_target) or self.entities[self.default_target]
