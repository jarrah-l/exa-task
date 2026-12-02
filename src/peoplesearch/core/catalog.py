"""Field catalog: the contract between a domain and the generic pipeline.

Each ``FieldSpec`` says which backend evaluates a field and how it may be queried. The router reads only this; the LLM parser renders it into its prompt. Adding a
new filterable attribute to the system is one catalog entry in the domain's schema, with its graph mapping
(``core.graph_model``) for a graph field.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .plan import Op


class FieldKind(str, Enum):
    """What kind of values a field holds, which decides how a query concept is resolved against the data.

    Resolution is chosen by kind, never by field name, so a new field needs a catalog entry, not code.
    """

    ENTITY = "entity"  # named things with ids: looked up by name
    CLOSED = "closed"  # a small closed set (<= ~50 values): the LLM picks from values derived from the data
    TAGS = "tags"  # a large open vocabulary of short labels: nearest neighbour over value embeddings
    TEXT = "text"  # free text: semantic + lexical search
    NUMBER = "number"  # numeric or year ranges
    PLACE = "place"  # locations
    EXEMPLAR = "exemplar"  # "like X": expanded by searching another collection


class Backend(str, Enum):
    GRAPH = "graph"  # structured filter evaluated by the graph store
    TEXT = "text"  # folded into the semantic/lexical text query
    EXPAND = "expand"  # resolved by text search over another collection, then rewritten to a graph field


@dataclass(frozen=True)
class Expansion:
    """How an EXPAND field is executed: search ``collection``, then rewrite the constraint to
    ``<field> IN <hits>``, where the field depends on the plan's target entity type
    (the same similar-items search can filter a related record for one target and the item itself for another)."""

    collection: str
    rewrite_to: dict[str, str]  # target entity type -> graph field
    top_n: int = 25


@dataclass(frozen=True)
class FieldSpec:
    name: str
    backend: Backend
    description: str
    ops: tuple[Op, ...]
    targets: tuple[str, ...]  # entity types this field can constrain
    # Fields sharing a scope must be satisfied by the *same* related record (two facts about one
    # relationship must hold for that one relationship). None means the field sits directly on the target entity.
    scope: str | None = None
    temporal: bool = False  # whether Temporal applies
    allowed_values: tuple[str, ...] | None = None  # closed vocabulary, if any
    expansion: Expansion | None = None
    example: str | None = None
    kind: FieldKind = FieldKind.TEXT
    # For TAGS fields: the name of the value vocabulary (built at ingest) concepts are resolved against.
    vocab: str | None = None
    # The entity type this field's values are, when it links the target to another entity (an employer
    # is a company). Such a field also accepts Op.WHERE: a nested plan over the linked type, which is
    # how multi-hop queries are expressed without a dedicated field per path.
    links: str | None = None

    @property
    def accepts(self) -> tuple[Op, ...]:
        """Ops the parser may use on this field."""
        return self.ops + ((Op.WHERE,) if self.links and Op.WHERE not in self.ops else ())

    @property
    def countable(self) -> bool:
        """A field on related records (any scope) can be counted: "how many of the entity's related
        records satisfy it" is always defined, so Aggregate.COUNT needs no per-field opt-in."""
        return self.scope is not None


@dataclass
class FieldCatalog:
    fields: dict[str, FieldSpec] = field(default_factory=dict)

    @classmethod
    def of(cls, *specs: FieldSpec) -> "FieldCatalog":
        return cls({s.name: s for s in specs})

    def get(self, name: str) -> FieldSpec | None:
        return self.fields.get(name)

    def for_target(self, target: str) -> list[FieldSpec]:
        return [f for f in self.fields.values() if target in f.targets]

    def __iter__(self):
        return iter(self.fields.values())
