"""In-memory name dictionaries (companies, schools, places) for fast entity lookup at query time.

Built once at ingest from the corpus and saved as JSON next to the text index, so the API process
can resolve "google" → company keys in microseconds without a database round trip.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from rapidfuzz import fuzz, process

from .ingest.records import Corpus
from .normalize import compact, fold, norm_company, school_aliases
from .vocab import PLACE_ALIASES


@dataclass
class Gazetteer:
    # name -> [(key, popularity)], most popular first. Popularity = number of people linked.
    companies: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    schools: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    places: set[str] = field(default_factory=set)
    display: dict[str, str] = field(default_factory=dict)  # key -> display name

    # ---- lookup ----

    def company(self, name: str, fuzzy: bool = False) -> list[str]:
        return self._lookup(self.companies, norm_company(name), fuzzy)

    def school(self, name: str, fuzzy: bool = False) -> list[str]:
        return self._lookup(self.schools, fold(name), fuzzy)

    @staticmethod
    def _lookup(table: dict, key: str, fuzzy: bool) -> list[str]:
        if not key:
            return []
        hits = table.get(key) or table.get(compact(key))
        if not hits and fuzzy and len(key) >= 4:
            # Typos ("comapnies"-style) and spacing; high cutoff because a wrong entity is worse than none.
            match = process.extractOne(key, table.keys(), scorer=fuzz.ratio, score_cutoff=90)
            hits = table.get(match[0]) if match else None
        return [k for k, _ in hits or []]

    def popularity(self, table: str, name: str) -> int:
        hits = getattr(self, table).get(name) or []
        return max((p for _, p in hits), default=0)

    # ---- build / persist ----

    @classmethod
    def build(cls, corpus: Corpus) -> "Gazetteer":
        g = cls()
        company_pop = Counter(p["company_key"] for p in corpus.positions)
        school_pop = Counter(e["school_key"] for e in corpus.education)
        companies: dict[str, dict[str, int]] = defaultdict(dict)
        for c in corpus.companies.values():
            pop = company_pop.get(c["key"], 0) + (1 if c["in_corpus"] else 0)
            for alias in set(c["aliases"]) | {c["name_norm"]}:
                if alias:
                    companies[alias][c["key"]] = pop
                    companies[compact(alias)][c["key"]] = pop
            g.display[c["key"]] = c["name"]
        schools: dict[str, dict[str, int]] = defaultdict(dict)
        for s in corpus.schools.values():
            for alias in school_aliases(s["name"]):
                schools[alias][s["key"]] = school_pop.get(s["key"], 0)
            g.display[s["key"]] = s["name"]
        g.companies = {k: sorted(v.items(), key=lambda kv: -kv[1]) for k, v in companies.items()}
        g.schools = {k: sorted(v.items(), key=lambda kv: -kv[1]) for k, v in schools.items()}

        places: set[str] = set(PLACE_ALIASES)
        for loc in [p.get("location") for p in corpus.people] + [p.get("location") for p in corpus.positions]:
            for part in (loc or "").split(","):
                if (f := fold(part)) and len(f) > 2:
                    places.add(f)
        g.places = places
        return g

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"companies": self.companies, "schools": self.schools,
                                    "places": sorted(self.places), "display": self.display}))

    @classmethod
    def load(cls, path: Path) -> "Gazetteer":
        d = json.loads(path.read_text())
        to_pairs = lambda t: {k: [tuple(x) for x in v] for k, v in t.items()}  # noqa: E731
        return cls(to_pairs(d["companies"]), to_pairs(d["schools"]), set(d["places"]), d["display"])
