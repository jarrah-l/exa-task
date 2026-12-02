"""A ``Domain`` bundles everything corpus-specific the generic pipeline needs.

The core (routing, execution, ranking, LLM parsing) only talks to this bundle. Supporting a new
corpus, or new entity types, means writing a new domain directory of data files (``core.domain_config``),
not code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from .catalog import FieldCatalog
from .interfaces import GraphStore, QueryParser, Resolver, TextStore
from .plan import Constraint
from .vocab import VocabIndex


@dataclass(frozen=True)
class EntitySpec:
    """A result entity type and where its searchable text lives."""

    name: str
    description: str  # used in the LLM prompt to pick the target type
    collection: str  # text collection whose hits identify entities of this type
    text_where: str | None = None  # extra filter on that collection (e.g. exclude stub records)
    # Filter on that collection selecting chunks that describe the entity at a point in time, keyed by
    # Temporal value ("current", "past", "former"). Lets a phrase searched as text match the entity's
    # *current* related record rather than any it ever had.
    temporal_where: dict[str, str] = field(default_factory=dict)
    # Scope -> the column of the collection's chunks holding the key of the node at that scope's other
    # end (a job chunk's employer), so a phrase can be searched within the records a graph filter chose.
    chunk_links: dict[str, str] = field(default_factory=dict)


@dataclass
class Domain:
    name: str
    catalog: FieldCatalog
    entities: dict[str, EntitySpec]
    default_target: str
    graph: GraphStore
    text: TextStore
    resolver: Resolver
    # Prompt material for the LLM parser: free-form guidance plus (query, plan-json) examples.
    llm_guidance: str = ""
    llm_examples: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    llm_kind_notes: dict[str, str] = field(default_factory=dict)  # appended per field kind (FieldKind value)
    # Optional extra filter on the target's text collection, given the text temporal and the graph
    # constraints, so a phrase is matched against the related record the constraints point at, not
    # any other one. Returns None when nothing applies.
    scoped_text_filter: Callable[[str, str | None, Sequence[Constraint]], str | None] | None = None
    # Share of each entity type with a value for a field, keyed (entity, field) and measured on the
    # data. Lets the core explain results that strict filters on sparse fields leave out.
    field_coverage: dict[tuple[str, str], float] = field(default_factory=dict)
    # Data-derived value statistics per field (closed-value counts, numeric percentiles) for the LLM prompt.
    field_stats: dict[str, dict[str, Any]] = field(default_factory=dict)

    # Value vocabularies for TAGS fields, by name (see core.vocab); resolution skips any that are missing.
    vocabs: dict[str, VocabIndex] = field(default_factory=dict)
    # Plain-text card per entity id for the verifier (reranker) to read, given the target type.
    # Defaults to the graph store's own cards.
    cards: Callable[[str, Sequence[str]], dict[str, str]] | None = None

    def render_cards(self, target: str, ids: Sequence[str]) -> dict[str, str]:
        return (self.cards or self.graph.cards)(target, ids)

    def entity(self, name: str | None) -> EntitySpec:
        return self.entities.get(name or self.default_target) or self.entities[self.default_target]
