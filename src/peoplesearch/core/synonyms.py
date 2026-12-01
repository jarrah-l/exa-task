"""Equivalent names (renames, nicknames, abbreviations) supplied as data, for any field.

The LLM parser already lists well-known alternate names itself. This file covers what a model can't
know or gets wrong: local nicknames, recent renames, house abbreviations. It is optional and empty by
default. Format (JSON), a list of groups; a group is either a plain list of names, which applies to
every field, or an object restricting it to some fields:

    [
      ["Facebook", "Meta"],
      {"fields": ["school", "staff_school"], "same": ["UC Berkeley", "Cal"]}
    ]

Expansion adds the other names of a group to a constraint's list value before resolution, so entity
lookups and tag resolution both see them.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from .plan import QueryPlan

log = logging.getLogger(__name__)


def _key(name: str) -> str:
    return " ".join(str(name).casefold().split())


@dataclass(frozen=True)
class _Group:
    names: tuple[str, ...]
    fields: frozenset[str] | None  # None = any field


class Synonyms:
    def __init__(self, groups: list[_Group] | None = None):
        self._by_name: dict[str, list[_Group]] = {}
        for g in groups or []:
            for n in g.names:
                self._by_name.setdefault(_key(n), []).append(g)

    @classmethod
    def load(cls, path: Path | None) -> "Synonyms":
        if path is None or not path.is_file():
            return cls()
        groups = []
        for entry in json.loads(path.read_text()):
            names, fields = (entry, None) if isinstance(entry, list) else (entry["same"], entry.get("fields"))
            if len(names) > 1:
                groups.append(_Group(tuple(names), frozenset(fields) if fields else None))
        log.info("loaded %d synonym groups from %s", len(groups), path)
        return cls(groups)

    def __len__(self) -> int:
        return len({id(g) for gs in self._by_name.values() for g in gs})

    def expand(self, plan: QueryPlan) -> QueryPlan:
        if not self._by_name:
            return plan
        for c in plan.constraints:
            if not isinstance(c.value, list):
                continue
            seen = {_key(v) for v in c.value}
            added = []
            for v in list(c.value):
                for g in self._by_name.get(_key(v), []):
                    if g.fields is None or c.field in g.fields:
                        for n in g.names:
                            if _key(n) not in seen:
                                seen.add(_key(n))
                                added.append(n)
            if added:
                c.value = list(c.value) + added
                plan.notes.append(f"{c.field}: also matched {', '.join(added)} (listed as the same)")
        return plan
