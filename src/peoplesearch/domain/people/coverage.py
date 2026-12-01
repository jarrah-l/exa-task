"""How much of the corpus has a value for each filterable field, measured at ingest.

Strict filters silently drop entities with no value ("revenue > $10M" can never match a company with
unknown revenue). The pipeline uses these shares to say so in its notes. Which record attribute backs
which field is corpus knowledge, so it lives here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from .catalog import COMPANY, PERSON

if TYPE_CHECKING:
    from .ingest.records import Corpus

COVERAGE_FILE = "coverage.json"

# (entity, field) -> attribute of the ingested record that the field filters on.
_COLUMNS: dict[tuple[str, str], str] = {
    (COMPANY, "industry"): "industry",
    (COMPANY, "headcount"): "employees",
    (COMPANY, "founded_year"): "founded_year",
    (COMPANY, "total_funding"): "total_funding",
    (COMPANY, "revenue"): "revenue",
    (COMPANY, "company_location"): "location_norm",
    (PERSON, "location"): "location_norm",
    (PERSON, "years_experience"): "total_months",
}


def compute(corpus: "Corpus") -> dict[tuple[str, str], float]:
    rows = {COMPANY: [c for c in corpus.companies.values() if c.get("in_corpus")], PERSON: corpus.people}
    out = {}
    for (entity, fld), column in _COLUMNS.items():
        records = rows[entity]
        if records:
            out[(entity, fld)] = round(sum(1 for r in records if r.get(column) not in (None, "", [])) / len(records), 3)
    return out


def save(coverage: dict[tuple[str, str], float], index_dir: Path) -> None:
    (index_dir / COVERAGE_FILE).write_text(json.dumps({f"{e}.{f}": v for (e, f), v in coverage.items()}, indent=2))


def load(index_dir: Path) -> dict[tuple[str, str], float]:
    path = index_dir / COVERAGE_FILE
    if not path.exists():
        return {}
    return {tuple(k.split(".", 1)): v for k, v in json.loads(path.read_text()).items()}
