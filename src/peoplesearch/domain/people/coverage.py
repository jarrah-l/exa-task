"""How much of the corpus has a value for each filterable field, measured at ingest.

Strict filters silently drop entities with no value ("revenue > $10M" can never match a company with
unknown revenue). The pipeline uses these shares to say so in its notes. Which record attribute backs
which field is corpus knowledge, so it lives here.
"""

from __future__ import annotations

import json
from collections import Counter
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


# ---- value statistics, shown to the query parser so it knows what the data looks like ----

STATS_FILE = "field_stats.json"

# CLOSED fields: field -> (records, attribute) whose values are counted. Positions hold the job fields.
_CLOSED = {"seniority": ("positions", "seniority"), "function": ("positions", "function")}
# NUMBER fields: field -> (records, attribute, divisor to the unit the field is queried in).
_NUMBERS = {
    "years_experience": ("people", "total_months", 12),
    "employer_size": ("companies", "employees", 1),
    "headcount": ("companies", "employees", 1),
    "founded_year": ("companies", "founded_year", 1),
    "total_funding": ("companies", "total_funding", 1),
    "revenue": ("companies", "revenue", 1),
    "graduation_year": ("education", "to_year", 1),
}
_PERCENTILES = (10, 25, 50, 75, 90)


def field_stats(corpus: "Corpus") -> dict[str, dict]:
    """Per field: value counts for closed fields; count, min, max and p10..p90 for number fields."""
    records = {"positions": corpus.positions, "people": corpus.people, "education": corpus.education,
               "companies": list(corpus.companies.values())}
    stats: dict[str, dict] = {}
    for fld, (source, column) in _CLOSED.items():
        counts = Counter(r[column] for r in records[source] if r.get(column))
        stats[fld] = {"values": dict(counts.most_common())}
    for fld, (source, column, divisor) in _NUMBERS.items():
        numbers = sorted(r[column] / divisor for r in records[source] if r.get(column) is not None)
        if not numbers:
            continue
        stats[fld] = {"count": len(numbers), "min": _round(numbers[0]), "max": _round(numbers[-1]),
                      **{f"p{q}": _round(_percentile(numbers, q)) for q in _PERCENTILES}}
    return stats


def _percentile(sorted_numbers: list[float], q: int) -> float:
    return sorted_numbers[round((len(sorted_numbers) - 1) * q / 100)]


def _round(x: float) -> float | int:
    return int(x) if x == int(x) else round(x, 1)


def save_stats(stats: dict[str, dict], index_dir: Path) -> None:
    (index_dir / STATS_FILE).write_text(json.dumps(stats, indent=1))


def load_stats(index_dir: Path) -> dict[str, dict]:
    path = index_dir / STATS_FILE
    return json.loads(path.read_text()) if path.exists() else {}
