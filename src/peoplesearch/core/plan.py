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
    RANGE = "range"  # value is [min, max]; either end may be null (see Constraint.exclusive)
    SIMILAR = "similar"  # value is an exemplar (name and/or description) to find look-alikes of
    # value is a nested plan describing the related entity by its own properties ("companies founded by
    # ex-Googlers"); only fields that link to another entity type accept it (FieldSpec.links)
    WHERE = "where"


class Temporal(str, Enum):
    """When a time-scoped fact (a relationship) must hold. Ignored by fields that are not time-scoped."""

    CURRENT = "current"
    PAST = "past"  # held at some point, not currently (another current one may exist with the same counterpart)
    FORMER = "former"  # held in the past AND no longer holds it now ("who left X")
    ANY = "any"


class Aggregate(str, Enum):
    """Rank by an aggregate over the related records that satisfy a constraint, instead of only
    requiring that one exists. Only fields whose catalog entry is ``countable`` accept one."""

    COUNT = "count"  # number of distinct related records satisfying it, most first


class Constraint(BaseModel):
    field: str
    op: Op
    value: Any
    temporal: Temporal = Temporal.ANY
    negate: bool = False
    # Hard constraints filter; soft ones only contribute to ranking.
    required: bool = True
    # "the most ... from X": still a filter (at least one), but results are ranked
    # by how many distinct related records satisfy it. At most one constraint per plan carries one.
    aggregate: Aggregate | None = None
    # Entity ids the value resolved to (filled by the domain resolver, or by running ``where``).
    # None = not resolvable/needed.
    resolved: list[str] | None = None
    # For Op.WHERE: the related entity's own plan (target = the field's linked entity type). It is
    # executed first and its result ids become ``resolved``, so plans nest to any depth.
    where: QueryPlan | None = None
    # For Op.RANGE: whether the min and the max bound are themselves excluded ("after 2018" excludes 2018,
    # "since 2018" includes it). Values are always [min, max]; this only changes the comparisons.
    exclusive: tuple[bool, bool] = (False, False)
    # The span of the original query this came from, kept for explanations.
    raw: str | None = None

    def describe(self) -> str:
        neg = "NOT " if self.negate else ""
        if self.where is not None:
            inner = "; ".join(c.describe() for c in self.where.constraints)
            text = f"; text: {self.where.text_query}" if self.where.text_query else ""
            when = "" if self.temporal == Temporal.ANY else f" ({self.temporal.value})"
            return f"{neg}{self.field} WHERE {self.where.target}({inner}{text}){when}"
        when = "" if self.temporal == Temporal.ANY else f" ({self.temporal.value})"
        agg = f" [rank by {self.aggregate.value}]" if self.aggregate else ""
        value = self.value
        if self.op is Op.RANGE and isinstance(value, list) and len(value) == 2:
            lo, hi = value
            value = f"{'(' if self.exclusive[0] else '['}{lo}, {hi}{')' if self.exclusive[1] else ']'}"
        return f"{neg}{self.field} {self.op.value} {value}{when}{agg}"


class QueryPlan(BaseModel):
    query: str
    target: str = ""  # entity type the results are made of (set by the parser; the domain has a default)
    constraints: list[Constraint] = Field(default_factory=list)
    # Residual intent that only semantic/lexical search can serve ("works on search ranking").
    text_query: str | None = None
    # A result count the query itself asks for ("top 5 ..."); caps the request's k.
    limit: int | None = None
    parser: str = "unknown"  # which parser produced this plan
    notes: list[str] = Field(default_factory=list)

    def with_constraints(self, constraints: list[Constraint]) -> "QueryPlan":
        return self.model_copy(update={"constraints": constraints})


Constraint.model_rebuild()
