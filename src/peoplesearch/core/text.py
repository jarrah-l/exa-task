"""Small text utilities shared across the pipeline."""

from __future__ import annotations

import re

_WORD = re.compile(r"[a-z0-9][a-z0-9+#.&'-]*")

STOPWORDS = frozenset(
    "a an and are as at be by for from has have in is it of on or that the to was were who with "
    "which whose whom this those these their them they any all find me show list".split()
)


def terms(text: str) -> list[str]:
    """Lowercased content words, stopwords removed."""
    return [t for t in _WORD.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


def make_snippet(text: str, query: str, width: int = 260) -> str:
    """A window of ``text`` around the densest cluster of query terms (or its start)."""
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    low = text.lower()
    positions = sorted(m.start() for t in set(terms(query)) for m in re.finditer(re.escape(t), low))
    if not positions:
        return text[:width].rsplit(" ", 1)[0] + " …"
    # Pick the start position whose window covers the most term hits.
    best = max(positions, key=lambda p: sum(1 for q in positions if p <= q < p + width))
    start = max(0, best - width // 4)
    end = min(len(text), start + width)
    snippet = text[start:end]
    return ("… " if start else "") + snippet.strip() + (" …" if end < len(text) else "")
