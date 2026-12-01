"""A value vocabulary built at ingest: every distinct value of a TAGS field, with its embedding.

On disk, under ``<index_dir>/vocab/``: ``<name>.values.json`` (a list of ``{"value", "count"}``) and
``<name>.npy`` (float32, one L2-normalised row per value, in the same order). Search is a plain fp32
matrix product: about 7 ms over 78k x 1536, where fp16 is an order of magnitude slower on CPU.
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

VOCAB_DIR = "vocab"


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
                vectors = np.load(self._vectors_file).astype(np.float32, copy=False)
                if vectors.ndim != 2 or len(rows) != len(vectors):
                    raise ValueError(f"{len(rows)} values but vectors of shape {vectors.shape}")
                self._values = [r["value"] for r in rows]
                self._counts = [int(r["count"]) for r in rows]
                self._vectors = vectors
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
