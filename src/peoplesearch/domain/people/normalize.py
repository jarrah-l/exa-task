"""Normalisation helpers shared by ingest (index time) and parsing (query time).

Using the same functions on both sides is what makes exact lookups work: a query's "Service Now"
and the data's "ServiceNow, Inc." must normalise to comparable keys.
"""

from __future__ import annotations

import re
import unicodedata

from .vocab import COMPANY_SUFFIXES, EXEC_TITLES, METROS, SENIORITY_TERMS

_NON_WORD = re.compile(r"[^a-z0-9&+#]+")


def fold(text: str) -> str:
    """Lowercase, strip accents, collapse non-word characters to single spaces."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return " ".join(_NON_WORD.sub(" ", text.lower()).split())


def norm_company(name: str) -> str:
    """'ServiceNow, Inc.' -> 'servicenow'. Also drops parentheticals like '(acquired by X)'."""
    name = re.sub(r"\(.*?\)", " ", name or "")
    tokens = fold(name).split()
    while tokens and tokens[-1] in COMPANY_SUFFIXES:
        tokens.pop()
    return " ".join(tokens)


def compact(text: str) -> str:
    """Space-insensitive key: 'service now' and 'servicenow' collide on purpose."""
    return text.replace(" ", "")


def padded(text: str) -> str:
    """' head of ai ' — padded word string so a substring test on ' term' is a word-prefix match.

    Stored on job titles/degrees; queries test ``CONTAINS ' ' + term``. That matches 'engineer' in
    'Senior Engineering Manager' (prefix) but not 'cto' in 'director' (mid-word).
    """
    return f" {fold(text)} "


def seniority_from_title(title: str) -> str | None:
    """Fallback seniority when the source record has no management_level."""
    t = padded(title)
    for abbr in EXEC_TITLES:
        if f" {abbr} " in t:
            return "C-Level"
    # Checked most-senior first: "Senior Director" is a Director.
    for term in ("chief", "vice president", "vp", "svp", "founder", "co founder", "partner", "head",
                 "director", "manager", "senior", "sr", "intern"):
        if f" {term} " in t:
            return _TITLE_SENIORITY.get(term) or SENIORITY_TERMS[term][0]
    return None


_TITLE_SENIORITY = {"co founder": "Founder", "chief": "C-Level", "president": "President/Vice President"}


_SCHOOL_STRIP = re.compile(r"^(the |united states |university of )|( university| college| school)$")


def school_aliases(name: str) -> set[str]:
    """Short forms people use for a school, derived mechanically from its official name.

    'University of California, Berkeley' -> {'university of california berkeley', 'berkeley'}
    'Stanford University' -> {'stanford university', 'stanford'}
    'United States Naval Academy' -> {..., 'naval academy'}
    'Massachusetts Institute of Technology' -> {..., 'mit'}
    """
    full = fold(name)
    if not full:
        return set()
    aliases = {full}
    stripped = full
    for _ in range(2):
        stripped = _SCHOOL_STRIP.sub("", stripped).strip()
    if len(stripped) > 3:
        aliases.add(stripped)
    if "," in name:
        tail = fold(name.rsplit(",", 1)[1])
        if len(tail) > 3:
            aliases.add(tail)
    words = [w for w in full.split() if w not in {"of", "the", "and", "at", "for", "in"}]
    if len(words) >= 3:
        aliases.add("".join(w[0] for w in words))  # acronym
    return aliases


def location_tags(*parts: str | None) -> str:
    """Searchable location string: the folded parts plus any metro area they belong to."""
    text = " | ".join(fold(p) for p in parts if p)
    for metro, cities in METROS.items():
        if any(c in text for c in cities):
            text += f" | {metro} | bay area"
    return f" {text} "
