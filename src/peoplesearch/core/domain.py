"""A ``Domain`` bundles everything corpus-specific the generic pipeline needs.

The core (routing, execution, ranking, LLM parsing) only talks to this bundle. Supporting a new
corpus, or new entity types, means writing a new domain package, not touching the core.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .catalog import FieldCatalog
from .interfaces import GraphStore, QueryParser, Resolver, TextStore


@dataclass(frozen=True)
class EntitySpec:
    """A result entity type and where its searchable text lives."""

    name: str
    description: str  # used in the LLM prompt to pick the target type
    collection: str  # text collection whose hits identify entities of this type
    text_where: str | None = None  # extra filter on that collection (e.g. exclude stub records)
    # Filter on that collection selecting chunks that describe the entity at a point in time, keyed by
    # Temporal value ("current", "past", "former"). Lets a role searched as text match the person's
    # *current* job rather than any job they ever held.
    temporal_where: dict[str, str] = field(default_factory=dict)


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
    # For closed-vocabulary fields: lower-cased words a parser may emit -> the allowed values they mean
    # (e.g. seniority "vp" -> "President/Vice President"). Values matching neither are dropped.
    value_aliases: dict[str, dict[str, tuple[str, ...]]] = field(default_factory=dict)

    def entity(self, name: str | None) -> EntitySpec:
        return self.entities.get(name or self.default_target) or self.entities[self.default_target]
