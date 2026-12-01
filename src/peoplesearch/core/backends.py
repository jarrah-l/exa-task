"""Which retrieval systems a search may use.

There are three: dense *vector* search and *lexical* (BM25 full-text) search, both served by the
text store, and the *graph* store. All three are on by default. Turning some off is meant for
ablations ("how good is graph-only?") and degraded modes, and is applied in routing and execution
only, so no store or domain code has to know about it.
"""

from __future__ import annotations

from dataclasses import dataclass

NAMES = ("vector", "lexical", "graph")


@dataclass(frozen=True)
class Backends:
    vector: bool = True
    lexical: bool = True
    graph: bool = True

    @classmethod
    def parse(cls, spec: str | None) -> "Backends":
        """``"vector,graph"`` -> vector and graph on, lexical off. Empty/None/"all" -> everything on."""
        if spec is None or spec.strip().lower() in ("", "all"):
            return cls()
        names = {s.strip().lower() for s in spec.split(",") if s.strip()}
        unknown = names - set(NAMES)
        if unknown:
            raise ValueError(f"unknown backend(s) {sorted(unknown)}; choose from {', '.join(NAMES)}")
        if not names:
            raise ValueError("at least one backend must be enabled")
        return cls(**{n: n in names for n in NAMES})

    @property
    def text_mode(self) -> str | None:
        """How the text store should search: ``hybrid``, ``vector``, ``lexical``, or None if neither is on."""
        if self.vector and self.lexical:
            return "hybrid"
        if self.vector:
            return "vector"
        if self.lexical:
            return "lexical"
        return None

    @property
    def enabled(self) -> list[str]:
        return [n for n in NAMES if getattr(self, n)]

    def __str__(self) -> str:
        return "+".join(self.enabled)
