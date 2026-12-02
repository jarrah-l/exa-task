"""Describe what a JSONL corpus can answer, derived from the data rather than written by hand.

For every field (and every field inside lists of objects, one level down) it reports how often the
field is filled, and a sketch of its values: the common values for low-cardinality fields, a range
for numeric ones, and a few examples otherwise. The output is a plain-text "capability profile" the
solvability step gives to the LLM, so it can tell which query constraints the records can support
(e.g. every location value is San Francisco) without anyone hardcoding those facts.

Nothing here knows about people or companies. Point it at any JSONL files.

Usage (from evals/):
  python solvability/profile_corpus.py --compact --corpus person=$D/people_sf_5k.jsonl company=$D/companies_sf_5k.jsonl \\
      --out solvability/corpus_profile.compact.md
"""

from __future__ import annotations  # the Mac runs Python 3.9

import argparse
import json
import re
from collections import Counter
from pathlib import Path

# Stop remembering new distinct values past this point; the field is then "high cardinality".
MAX_TRACKED_VALUES = 3000
# Fields with at most this many distinct values are listed in full.
LIST_ALL_UP_TO = 25
TOP_VALUES = 8
MAX_LINE_CHARS = 300
# Fields filled in fewer than this share of records (or list items) are left out as noise.
MIN_FILL = 0.005
EXAMPLES = 4
MAX_VALUE_CHARS = 60

URL_RE = re.compile(r"^(https?://|www\.)", re.IGNORECASE)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}|^[A-Z][a-z]{2,8} \d{4}$")

# The compact profile, sent to the LLM, keeps only fields that can plausibly anchor a search
# constraint: reasonably filled, not dates or ids, not bookkeeping counters.
COMPACT_MIN_FILL = 0.03
COMPACT_TOP_VALUES = 6
COMPACT_LINE_CHARS = 170
NUMBER_RE = re.compile(r"^-?\d+(\.\d+)?$")


def is_empty(value) -> bool:
    return value is None or value == "" or value == [] or value == {}


class FieldStats:
    def __init__(self):
        self.filled = 0
        self.values = Counter()
        self.overflow = False
        self.numbers = []
        self.kinds = Counter()
        self.list_lengths = []
        self.subkeys = Counter()

    def observe(self, value):
        if is_empty(value):
            return
        self.filled += 1
        self.kinds[type(value).__name__] += 1
        if isinstance(value, list):
            self.list_lengths.append(len(value))
            for item in value:
                if isinstance(item, (str, int, float)):
                    self._count(item)
            return
        if isinstance(value, (str, int, float, bool)):
            self._count(value)

    def _count(self, value):
        text = str(value).strip()
        if NUMBER_RE.match(text):
            self.numbers.append(float(text))
        if text in self.values or len(self.values) < MAX_TRACKED_VALUES:
            self.values[text] += 1
        else:
            self.overflow = True

    def looks_like_bookkeeping(self) -> bool:
        """Dates, timestamps and ids: they can't decide a search constraint on their own."""
        if not self.values:
            return False
        top = [v for v, _ in self.values.most_common(EXAMPLES)]
        if all(DATE_RE.match(v) for v in top):
            return True
        unique_share = len(self.values) / max(sum(self.values.values()), 1)
        return all(NUMBER_RE.match(v) and len(v) >= 6 for v in top) and unique_share > 0.3

    def sketch(self) -> str:
        parts = []
        if self.subkeys:
            return "object with keys: " + ", ".join(k for k, _ in self.subkeys.most_common(12))
        if self.list_lengths:
            lengths = sorted(self.list_lengths)
            parts.append(f"list, median {lengths[len(lengths) // 2]} items")
        values = self.values
        if not values:
            return "; ".join(parts)
        if all(URL_RE.match(v) for v, _ in values.most_common(EXAMPLES)):
            parts.append("URLs")
            return "; ".join(parts)
        numeric_share = len(self.numbers) / max(sum(values.values()), 1)
        distinct = f"{len(values)}{'+' if self.overflow else ''} distinct"
        if numeric_share > 0.9 and len(values) > LIST_ALL_UP_TO:
            nums = sorted(self.numbers)
            pick = lambda q: _fmt(nums[min(int(q * len(nums)), len(nums) - 1)])
            parts.append(f"numeric, min {_fmt(nums[0])}, p10 {pick(0.1)}, median {pick(0.5)}, p90 {pick(0.9)}, max {_fmt(nums[-1])}")
        elif len(values) <= LIST_ALL_UP_TO and not self.overflow:
            parts.append("values: " + ", ".join(f"{_short(v)} ({n})" for v, n in values.most_common()))
        elif values.most_common(1)[0][1] > 1:
            top = ", ".join(f"{_short(v)} ({n})" for v, n in values.most_common(TOP_VALUES))
            parts.append(f"{distinct}; most common: {top}")
        else:
            parts.append(f"{distinct}, e.g. " + " | ".join(_short(v) for v, _ in values.most_common(EXAMPLES)))
        return "; ".join(parts)


def _fmt(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 100 or x == int(x) else f"{x:.2f}"


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= MAX_VALUE_CHARS else text[:MAX_VALUE_CHARS - 1] + "…"


def profile(path: str | Path) -> tuple[int, dict[str, FieldStats], dict[str, int]]:
    """Stream the file once. Returns (records, field path -> stats, list field -> total items).

    Lists of objects and plain objects are expanded one level ("experience.company_hq_city"), and
    their sub-field fill rates are counted per item, not per record.
    """
    n, stats, items = 0, {}, Counter()
    get = lambda key: stats.setdefault(key, FieldStats())
    with open(path) as f:
        for line in f:
            record = json.loads(line)
            n += 1
            for key, value in record.items():
                if isinstance(value, list) and any(isinstance(v, dict) for v in value):
                    get(key).observe(value)
                    for item in value:
                        if isinstance(item, dict):
                            items[key] += 1
                            for sub, sub_value in item.items():
                                if not isinstance(sub_value, (dict, list)) or _is_flat_list(sub_value):
                                    get(f"{key}.{sub}").observe(sub_value)
                elif isinstance(value, dict):
                    # Objects are summarised by their keys only: their values are mostly time series
                    # and breakdowns, which would bloat the profile without saying anything new.
                    get(key).observe(value)
                    for sub in value:
                        get(key).subkeys[sub] += 1
                else:
                    get(key).observe(value)
    return n, stats, items


def _is_flat_list(value) -> bool:
    return isinstance(value, list) and all(not isinstance(v, (dict, list)) for v in value)


def render(name: str, path: str | Path, compact: bool = False) -> str:
    n, stats, items = profile(path)
    global TOP_VALUES
    top_values, TOP_VALUES = TOP_VALUES, (COMPACT_TOP_VALUES if compact else TOP_VALUES)
    try:
        return _render(name, n, stats, items, compact)
    finally:
        TOP_VALUES = top_values


def _render(name, n, stats, items, compact) -> str:
    lines = [f"## {name} records ({n:,})", ""]
    for key in sorted(stats, key=lambda k: (k.split(".")[0], "." in k, k)):
        s = stats[key]
        parent = key.split(".")[0]
        base = items[parent] if "." in key else n
        if s.filled < (COMPACT_MIN_FILL if compact else MIN_FILL) * base:
            continue  # (almost) never filled: unlisted fields are treated as absent
        if compact and (s.looks_like_bookkeeping() or s.subkeys):
            continue
        sketch = s.sketch()
        if sketch.endswith("URLs"):
            continue  # links can't satisfy a search constraint
        if "." in key:
            share = f"{100 * s.filled / base:.0f}% of {base:,} items"
            label = f"  {key}"
        else:
            share = f"{100 * s.filled / n:.1f}% of records"
            label = key
        line = f"- {label} [{share}]: {sketch}".rstrip(": ")
        limit = COMPACT_LINE_CHARS if compact else MAX_LINE_CHARS
        lines.append(line if len(line) <= limit else line[:limit - 1] + "…")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpus", nargs="+", required=True, metavar="NAME=PATH",
                        help="one entry per entity type, e.g. person=people.jsonl company=companies.jsonl")
    parser.add_argument("--out", required=True)
    parser.add_argument("--compact", action="store_true", help="the short version sent to the LLM")
    args = parser.parse_args()

    sections = ["# Corpus capability profile",
                "",
                "Generated by profile_corpus.py from the raw records. Fill rates are shares of records, or of "
                "list items for nested fields. Fields filled in under 0.5% of records, "
                "and link fields, are left out.",
                ""]
    for spec in args.corpus:
        name, _, path = spec.partition("=")
        sections.append(render(name, path, args.compact))
        sections.append("")
    Path(args.out).write_text("\n".join(sections))
    print(f"wrote {args.out} ({len(sections[-2]):,} chars in the last section)")


if __name__ == "__main__":
    main()
