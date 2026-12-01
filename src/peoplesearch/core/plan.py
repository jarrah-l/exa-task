"""The structured query representation (``QueryPlan``) that every stage of the pipeline works on.

A plan is a list of typed ``Constraint``s plus an optional free-text residual. It is deliberately
backend-neutral: a constraint names a *field* from the domain's ``FieldCatalog``, and the catalog,
not the parser, decides which system can evaluate that field. That keeps parsers (rules or LLM)
ignorant of storage, and lets the router stay generic.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Op(str, Enum):
    IN = "in"  # value is a list of discrete values / entity names; any may match
    MATCH = "match"  # value is a list of keywords/phrases matched fuzzily against text fields
    RANGE = "range"  # value is [min, max]; either end may be null
    SIMILAR = "similar"  # value is an exemplar (name and/or description) to find look-alikes of


class Temporal(str, Enum):
    """When a time-scoped fact (e.g. a job) must hold. Ignored by fields that are not time-scoped."""

    CURRENT = "current"
    PAST = "past"  # held at some point, not currently (another current role may exist at the same place)
    FORMER = "former"  # held in the past AND no longer holds it now ("people who left X")
    ANY = "any"


class Constraint(BaseModel):
    field: str
    op: Op
    value: Any
    temporal: Temporal = Temporal.ANY
    negate: bool = False
    # Hard constraints filter; soft ones only contribute to ranking.
    required: bool = True
    # Entity ids the value resolved to (filled by the domain resolver). None = not resolvable/needed.
    resolved: list[str] | None = None
    # The span of the original query this came from, kept for explanations.
    raw: str | None = None

    def describe(self) -> str:
        neg = "NOT " if self.negate else ""
        when = "" if self.temporal == Temporal.ANY else f" ({self.temporal.value})"
        return f"{neg}{self.field} {self.op.value} {self.value}{when}"


class QueryPlan(BaseModel):
    query: str
    target: str = "person"  # entity type the results are made of
    constraints: list[Constraint] = Field(default_factory=list)
    # Residual intent that only semantic/lexical search can serve ("works on search ranking").
    text_query: str | None = None
    parser: str = "unknown"  # which parser produced this plan
    notes: list[str] = Field(default_factory=list)

    def with_constraints(self, constraints: list[Constraint]) -> "QueryPlan":
        return self.model_copy(update={"constraints": constraints})
