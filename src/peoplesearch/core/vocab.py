"""A value vocabulary built at ingest: every distinct value of a TAGS field, with its embedding.

On disk, under ``<index_dir>/vocab/``: ``<name>.values.json`` (a list of ``{"value", "count"}``) and
``<name>.npy`` (float32, one L2-normalised row per value, in the same order). Search is a plain fp32
matrix product: about 7 ms over 78k x 1536, where fp16 is an order of magnitude slower on CPU.

Besides nearest-neighbour search, the index answers two questions without any embedding call: whether a
phrase *is* a value (``has``), and which values contain a run of the query's words (``containing``), which
is how candidate values are shown to the parser before it answers.
"""

from __future__ import annotations

import json
import logging
import re
import threading
from collections import defaultdict
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

VOCAB_DIR = "vocab"

_WORD = re.compile(r"[a-z0-9]+")


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


class VocabIndex:
    def __init__(self, directory: Path, name: str):
        self.name = name
        self._values_file = directory / f"{name}.values.json"
        self._vectors_file = directory / f"{name}.npy"
        self._lock = threading.Lock()
        self._loaded = False
        self._values: list[str] = []
        self._counts: list[int] = []
        self._vectors: np.ndarray | None = None
        self._local_file = directory / f"{name}.local.npy"
        self._carriers_file = directory / f"{name}.carriers.json"
        self._carriers: list[list[int]] = []  # per record: rows of the values it carries
        self._carried_by: list[list[int]] = []  # per value row: the records carrying it
        self._local: np.ndarray | None = None  # same values embedded by the in-process model, if built
        self._by_value: dict[str, int] = {}  # lower-cased value -> row
        self._by_word: dict[str, list[int]] = {}  # word -> rows whose value contains it
        self._padded: list[str] = []  # each value's words joined and space-padded, for run matching

    @classmethod
    def for_index_dir(cls, index_dir: Path, name: str) -> "VocabIndex":
        return cls(index_dir / VOCAB_DIR, name)

    @property
    def available(self) -> bool:
        """True once the vocabulary files have loaded; loads them on first use."""
        self._load()
        return self._vectors is not None

    def _load(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            try:
                rows = json.loads(self._values_file.read_text())
                # Memory-mapped: a large vocabulary is hundreds of MB, and mapped pages are reclaimable
                # page cache shared across processes instead of private heap.
                vectors = np.load(self._vectors_file, mmap_mode="r").astype(np.float32, copy=False)
                if vectors.ndim != 2 or len(rows) != len(vectors):
                    raise ValueError(f"{len(rows)} values but vectors of shape {vectors.shape}")
                self._values = [r["value"] for r in rows]
                self._counts = [int(r["count"]) for r in rows]
                self._vectors = vectors
                if self._local_file.exists():
                    local = np.load(self._local_file).astype(np.float32, copy=False)
                    if len(local) == len(rows):
                        self._local = local
                    else:
                        log.warning("vocabulary %r: local vectors are stale (%d rows); ignored", self.name, len(local))
                if self._carriers_file.exists():
                    self._carriers = json.loads(self._carriers_file.read_text())
                    self._carried_by = [[] for _ in self._values]
                    for record, rows in enumerate(self._carriers):
                        for r in rows:
                            if r < len(self._values):
                                self._carried_by[r].append(record)
                self._by_value = {v.lower(): i for i, v in enumerate(self._values)}
                self._padded = [" " + " ".join(words(v)) + " " for v in self._values]
                by_word: dict[str, list[int]] = defaultdict(list)
                for i, v in enumerate(self._values):
                    for w in set(words(v)):
                        by_word[w].append(i)
                self._by_word = dict(by_word)
            except (OSError, ValueError, KeyError, TypeError) as e:
                log.warning("vocabulary %r unavailable: %s", self.name, e)
            self._loaded = True

    def match(self, vector: np.ndarray, tau: float, limit: int) -> list[tuple[str, float, int]]:
        """Values whose cosine similarity to ``vector`` is at least ``tau``: (value, similarity, count), best first."""
        if not self.available:
            return []
        sims = self._vectors @ np.asarray(vector, dtype=np.float32)
        keep = np.flatnonzero(sims >= tau)
        if len(keep) > limit:  # cheap partial selection before sorting the survivors
            keep = keep[np.argpartition(-sims[keep], limit - 1)[:limit]]
        keep = keep[np.argsort(-sims[keep], kind="stable")]
        return [(self._values[i], float(sims[i]), self._counts[i]) for i in keep]

    def has(self, phrase: str) -> str | None:
        """The vocabulary's own spelling of ``phrase`` if it is a value (ignoring case), else None."""
        if not self.available:
            return None
        i = self._by_value.get(phrase.strip().lower())
        return None if i is None else self._values[i]

    @property
    def has_local(self) -> bool:
        return self.available and self._local is not None

    def nearest_local(self, vector: np.ndarray, limit: int) -> list[tuple[str, float, int]]:
        """The ``limit`` values nearest to ``vector`` in the in-process model's space: (value, similarity, count)."""
        if not self.has_local or limit <= 0:
            return []
        sims = self._local @ np.asarray(vector, dtype=np.float32)
        top = np.argpartition(-sims, min(limit, len(sims)) - 1)[:limit]
        top = top[np.argsort(-sims[top], kind="stable")]
        return [(self._values[i], float(sims[i]), self._counts[i]) for i in top]

    def share(self, value: str) -> float | None:
        """Fraction of the carrying records that carry ``value``; None without carrier data."""
        i = self._by_value.get(value.lower()) if self.available else None
        if i is None or not self._carriers:
            return None
        return len(self._carried_by[i]) / len(self._carriers)

    def siblings(self, values: list[str], min_share: float, limit: int) -> list[str]:
        """Values most of whose carriers already carry one of ``values``: narrower or sibling labels
        that co-occur with them ("health technology" alongside "healthcare"). A broad parent fails the
        test because most of its carriers are elsewhere. Best overlap first; empty without carrier data."""
        if not self.available or not self._carriers:
            return []
        rows = {self._by_value[v.lower()] for v in values if v.lower() in self._by_value}
        admitted = {rec for r in rows for rec in self._carried_by[r]}
        overlap: dict[int, int] = {}
        for rec in admitted:
            for r in self._carriers[rec]:
                if r not in rows:
                    overlap[r] = overlap.get(r, 0) + 1
        # Lower confidence bound of the overlap share, not the raw share: a label carried by one or two
        # records that happen to overlap ("microsoft word" on one AI company) is no evidence of kinship.
        ratio = {r: _wilson_lower(n, len(self._carried_by[r])) for r, n in overlap.items()}
        keep = sorted((r for r, x in ratio.items() if x >= min_share), key=lambda r: (-ratio[r], -len(self._carried_by[r])))
        return [self._values[r] for r in keep[:limit]]

    def vector(self, value: str) -> np.ndarray | None:
        """The stored embedding of an exact value (as spelled by ``has``)."""
        i = self._by_value.get(value.lower()) if self.available else None
        return None if i is None else self._vectors[i]

    def containing(self, text: str, max_words: int = 3, per_phrase: int = 3, limit: int = 24) -> list[tuple[str, int]]:
        """Values that contain a run of 1..max_words consecutive words of ``text``: (value, count).

        Longer runs come first, and within a run an exact value beats one that merely contains it, then
        the more common value wins. Pure lookups over a word index, so it costs well under a millisecond
        and needs no embedding.
        """
        if not self.available:
            return []
        tokens = words(text)
        found: dict[str, int] = {}
        for n in range(min(max_words, len(tokens)), 0, -1):
            for start in range(len(tokens) - n + 1):
                run = tokens[start:start + n]
                rows = min((self._by_word.get(w, []) for w in run), key=len)
                padded = " " + " ".join(run) + " "
                hits = [i for i in rows if padded in self._padded[i]]
                hits.sort(key=lambda i: (self._padded[i] != padded, -self._counts[i]))
                for i in hits[:per_phrase]:
                    found.setdefault(self._values[i], self._counts[i])
                if len(found) >= limit:
                    return list(found.items())[:limit]
        return list(found.items())


def _wilson_lower(hits: int, n: int, z: float = 1.96) -> float:
    """Lower bound of the 95% Wilson score interval for a proportion of ``hits`` out of ``n``."""
    if n == 0:
        return 0.0
    p = hits / n
    centre = p + z * z / (2 * n)
    spread = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return (centre - spread) / (1 + z * z / n)
