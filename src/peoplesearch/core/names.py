"""Name and place normalisation, configured per domain (``names.toml``), shared by ingest and query time.

Using the same functions on both sides is what makes exact lookups work: a query's name and the data's
name must normalise to comparable keys. What to strip, which short forms to derive and which places are
aliases of each other is data; this module only applies it.
"""

from __future__ import annotations

import re
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

_NON_WORD = re.compile(r"[^a-z0-9&+#]+")


def fold(text: str) -> str:
    """Lowercase, strip accents, collapse non-word characters to single spaces."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return " ".join(_NON_WORD.sub(" ", text.lower()).split())


def padded(text: str) -> str:
    """' head of ai ' — padded word string so a substring test on ' term' is a word-prefix match.

    That matches 'engineer' in 'Senior Engineering Manager' (prefix) but not 'cto' in 'director' (mid-word).
    """
    return f" {fold(text)} "


def compact(text: str) -> str:
    """Space-insensitive key: 'service now' and 'servicenow' collide on purpose."""
    return text.replace(" ", "")


@dataclass(frozen=True)
class AliasRules:
    """Short forms derived mechanically from an official name (stripped affixes, comma tail, acronym)."""

    strip: tuple[re.Pattern, ...] = ()
    strip_passes: int = 1
    min_length: int = 4
    comma_tail: bool = False
    acronym_min_words: int = 0  # 0: no acronyms
    acronym_skip: frozenset[str] = frozenset()

    def aliases(self, name: str) -> set[str]:
        full = fold(name)
        if not full:
            return set()
        out = {full}
        stripped = full
        for _ in range(self.strip_passes):
            for pattern in self.strip:
                stripped = pattern.sub("", stripped).strip()
        if len(stripped) >= self.min_length:
            out.add(stripped)
        if self.comma_tail and "," in name:
            tail = fold(name.rsplit(",", 1)[1])
            if len(tail) >= self.min_length:
                out.add(tail)
        words = [w for w in full.split() if w not in self.acronym_skip]
        if self.acronym_min_words and len(words) >= self.acronym_min_words:
            out.add("".join(w[0] for w in words))
        return out


@dataclass(frozen=True)
class NameRules:
    drop_parenthetical: bool = False
    strip_trailing: frozenset[str] = frozenset()
    alias_rules: AliasRules | None = None

    def normalize(self, name: str) -> str:
        """'ServiceNow, Inc.' -> 'servicenow' (with the company rules)."""
        if self.drop_parenthetical:
            name = re.sub(r"\(.*?\)", " ", name or "")
        tokens = fold(name).split()
        while tokens and tokens[-1] in self.strip_trailing:
            tokens.pop()
        return " ".join(tokens)

    def aliases(self, name: str) -> set[str]:
        """Every lookup form of ``name``: its normal form plus any derived short forms."""
        found = self.alias_rules.aliases(name) if self.alias_rules else set()
        return {a for a in found | {self.normalize(name)} if a}


@dataclass(frozen=True)
class Names:
    rules: dict[str, NameRules] = field(default_factory=dict)
    place_aliases: dict[str, tuple[str, ...]] = field(default_factory=dict)
    metros: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = ()  # (tags, cities)

    @classmethod
    def load(cls, path: Path) -> "Names":
        if not path.exists():
            return cls()
        data = tomllib.loads(path.read_text())
        rules = {}
        for name, r in data.get("rules", {}).items():
            a = r.get("aliases")
            alias_rules = AliasRules(
                strip=tuple(re.compile(p) for p in a.get("strip", ())), strip_passes=a.get("strip_passes", 1),
                min_length=a.get("min_length", 4), comma_tail=a.get("comma_tail", False),
                acronym_min_words=a.get("acronym_min_words", 0), acronym_skip=frozenset(a.get("acronym_skip", ())),
            ) if a else None
            rules[name] = NameRules(r.get("drop_parenthetical", False), frozenset(r.get("strip_trailing", ())),
                                    alias_rules)
        places = data.get("places", {})
        return cls(rules, {k: tuple(v) for k, v in places.get("aliases", {}).items()},
                   tuple((tuple(m["tags"]), tuple(m["cities"])) for m in places.get("metros", ())))

    def normalizer(self, rules: str | None) -> NameRules:
        return self.rules.get(rules or "", NameRules())

    def place_tags(self, *parts: str | None) -> str:
        """Searchable location string: the folded parts plus the tags of any metro area they belong to."""
        text = " | ".join(fold(p) for p in parts if p)
        for tags, cities in self.metros:
            if any(c in text for c in cities):
                text += "".join(f" | {t}" for t in tags)
        return f" {text} "

    def canonical_places(self, values: list[str]) -> list[str]:
        return list(dict.fromkeys(v for x in values for v in self.place_aliases.get(fold(x), (fold(x),))))
