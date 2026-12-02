"""Value vocabularies: every distinct value of a field, with counts and embeddings, written to disk.

A vocabulary lets a query concept be resolved against the values that actually exist, by nearest
neighbour over their embeddings. Two files per vocabulary, rows in the same order (sorted by value):

    <dir>/<name>.values.json   [{"value": str, "count": int}, ...]
    <dir>/<name>.npy           float32 (n, dim), each row L2-normalised, so a dot product is a cosine

Optionally ``<name>.carriers.json`` lists, for every record carrying values (e.g. every company), the
row numbers of its values. Value co-occurrence comes from it (``VocabIndex.siblings``).

Optionally ``<name>.local.npy``, holds the same values embedded by a small in-process model
(see ``write_local_vectors``), used to show the parser candidate values before it answers.
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Protocol, Sequence

import numpy as np

log = logging.getLogger(__name__)


class TextEmbedder(Protocol):
    """Anything that turns texts into a (len(texts), dim) array, e.g. ``EmbeddingCache``."""

    def embed(self, texts: Sequence[str]) -> np.ndarray: ...


LOCAL_SUFFIX = ".local"


def write_vocabulary(name: str, counts: Counter, embedder: TextEmbedder, out_dir: Path, chunk: int = 4096,
                     carriers: Sequence[Sequence[str]] | None = None) -> int:
    """Write the vocabulary ``name`` for ``counts`` (value -> occurrences) and return its size.

    Embedding is chunked into a memory-mapped array, so peak memory is one chunk, not the whole matrix
    (80k values x 1536 dims is ~490 MB).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    values = sorted(counts)
    (out_dir / f"{name}.values.json").write_text(
        json.dumps([{"value": v, "count": counts[v]} for v in values], ensure_ascii=False))
    if carriers is not None:
        row = {v: i for i, v in enumerate(values)}
        rows = [sorted({row[v] for v in vs if v in row}) for vs in carriers]
        (out_dir / f"{name}.carriers.json").write_text(json.dumps([r for r in rows if r], separators=(",", ":")))
    _write_vectors(out_dir / f"{name}.npy", values, embedder, chunk, name)
    return len(values)


def write_local_vectors(name: str, embedder: TextEmbedder, out_dir: Path, chunk: int = 4096) -> int:
    """Embed an existing vocabulary's values with ``embedder`` into ``<name>.local.npy``; returns its size."""
    values = [r["value"] for r in json.loads((out_dir / f"{name}.values.json").read_text())]
    _write_vectors(out_dir / f"{name}{LOCAL_SUFFIX}.npy", values, embedder, chunk, f"{name} (local)")
    return len(values)


def _write_vectors(path: Path, values: list[str], embedder: TextEmbedder, chunk: int, label: str) -> None:
    if not values:
        np.save(path, np.zeros((0, 0), dtype=np.float32))
        return
    matrix = None
    for i in range(0, len(values), chunk):
        vectors = np.asarray(embedder.embed(values[i : i + chunk]), dtype=np.float32)
        vectors = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
        if matrix is None:  # the dimension is only known after the first batch
            matrix = np.lib.format.open_memmap(path, mode="w+", dtype=np.float32,
                                               shape=(len(values), vectors.shape[1]))
        matrix[i : i + len(vectors)] = vectors
        log.info("vocabulary %s: embedded %d of %d", label, min(i + chunk, len(values)), len(values))
    matrix.flush()
