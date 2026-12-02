"""Evidence cards: short plain-text summaries of entities, rendered from templates in the domain schema.

Template syntax, kept deliberately small:

    {name}            a property; a list is joined with ", "
    {a|b|?}           the first non-empty of properties a and b, else the literal "?"
    {months/12:.0f}   divided by 12, then formatted with ".0f"
    {tags#8}          the first 8 items of a list
    [ ({industry})]   an optional segment, left out when a placeholder in it is empty

A whole line is left out when one of its placeholders is empty (and has no literal fallback).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

_PLACEHOLDER = re.compile(r"\{([^{}]+)\}")
_OPTIONAL = re.compile(r"\[([^\[\]]*)\]")
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class _Missing(Exception):
    pass


def _empty(v: Any) -> bool:
    return v is None or v == "" or v == [] or v == 0 or v is False


def _value(expr: str, row: dict[str, Any]) -> str:
    fmt = ""
    if ":" in expr:
        expr, fmt = expr.split(":", 1)
    for alt in expr.split("|"):
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(?:#(\d+))?(?:/([\d.]+))?$", alt)
        if m is None or not _IDENT.match(m.group(1)):
            return alt  # a literal fallback
        v = row.get(m.group(1))
        if _empty(v):
            continue
        if isinstance(v, list):
            items = [str(x) for x in v if not _empty(x)]
            return ", ".join(items[: int(m.group(2))] if m.group(2) else items)
        if m.group(3):
            v = v / float(m.group(3))
        return format(v, fmt) if fmt else str(v)
    raise _Missing


def render(template: str, row: dict[str, Any]) -> str:
    """``template`` filled from ``row``; "" when a required placeholder is empty."""

    def fill(text: str) -> str:
        return _PLACEHOLDER.sub(lambda m: _value(m.group(1), row), text)

    def optional(m: re.Match) -> str:
        try:
            return fill(m.group(1))
        except _Missing:
            return ""

    try:
        return fill(_OPTIONAL.sub(optional, template))
    except _Missing:
        return ""


@dataclass(frozen=True)
class Related:
    """Lines for the records reached through one scope (each a dict of link and far-node properties)."""

    scope: str
    require_any: tuple[str, ...] = ()
    current: str | None = None  # template for records that hold now; None: no current/past split
    past: str | None = None
    past_limit: int | None = None
    recency: tuple[str, ...] = ()  # properties sorting past records, most recent first
    item: str | None = None  # template for each record, joined into one line
    prefix: str = ""
    join: str = "; "
    limit: int | None = None

    def lines(self, records: list[dict[str, Any]]) -> list[str]:
        records = [r for r in records if not self.require_any or any(not _empty(r.get(k)) for k in self.require_any)]
        if self.item is not None:
            items = [render(self.item, r) for r in records]
            items = [x for x in items if x][: self.limit]
            return [self.prefix + self.join.join(items)] if items else []
        current = [r for r in records if r.get("_current")]
        past = sorted((r for r in records if not r.get("_current")),
                      key=lambda r: tuple(r.get(k) or 0 for k in self.recency), reverse=True)[: self.past_limit]
        return [render(self.current or "", r) for r in current] + [render(self.past or "", r) for r in past]


@dataclass(frozen=True)
class CardSpec:
    lines: tuple[str, ...] = ()
    related: tuple[Related, ...] = ()
    max_chars: int = 600
    # Rich cards: an "About:" excerpt from the entity's own text chunks, those whose metadata matches
    # ``about_where`` (e.g. a person's profile, not the job chunks the graph card already lists).
    about_where: dict[str, Any] = field(default_factory=dict)
    about_chars: int = 400

    @classmethod
    def from_config(cls, c: dict[str, Any]) -> "CardSpec":
        related = tuple(Related(
            scope=r["scope"], require_any=tuple(r.get("require_any", ())), current=r.get("current"),
            past=r.get("past"), past_limit=r.get("past_limit"), recency=tuple(r.get("recency", ())),
            item=r.get("item"), prefix=r.get("prefix", ""), join=r.get("join", "; "), limit=r.get("limit"),
        ) for r in c.get("related", ()))
        return cls(tuple(c.get("lines", ())), related, c.get("max_chars", 600), dict(c.get("about_where", {})),
                   c.get("about_chars", 400))

    def render(self, node: dict[str, Any], related: dict[str, list[dict[str, Any]]]) -> str:
        lines = [render(t, node) for t in self.lines]
        for r in self.related:
            lines += r.lines(related.get(r.scope, []))
        return "\n".join(line for line in lines if line)[: self.max_chars]


@dataclass(frozen=True)
class Cards:
    by_entity: dict[str, CardSpec] = field(default_factory=dict)

    @classmethod
    def from_config(cls, cards: dict[str, Any]) -> "Cards":
        return cls({name: CardSpec.from_config(c) for name, c in cards.items()})


class RichCards:
    """Graph cards plus what only the documents say (a person's own summary, a company's description):
    without it a reranker cannot tell an AI company from any other "Software Development" company."""

    def __init__(self, graph, text, entities, cards: Cards):
        self.graph = graph  # a GraphStore
        self.text = text  # a TextStore
        self.entities = entities
        self.cards = cards

    def __call__(self, target: str, ids) -> dict[str, str]:
        cards = self.graph.cards(target, ids)
        spec = self.cards.by_entity.get(target, CardSpec())
        about: dict[str, str] = {}
        for chunk in self.text.fetch(self.entities[target].collection, list(ids)):
            if all(chunk.meta.get(k) == v for k, v in spec.about_where.items()):
                about.setdefault(chunk.entity_id, chunk.text)
        return {i: f"{card}\nAbout: {about[i][:spec.about_chars]}" if about.get(i) else card
                for i, card in cards.items()}
