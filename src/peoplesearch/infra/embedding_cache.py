"""Persistent embedding cache, so ingest is resumable and re-ingest only embeds changed text.

Vectors are stored in a LanceDB table per embedding model, keyed by a hash of the text. Embeddings
are written to it every ``flush_every`` texts, so cancelling ingest loses at most one flush worth of
work; the next run finds everything already embedded and skips straight to building the indexes.
"""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Sequence

import numpy as np

from peoplesearch.core.interfaces import Embedder

log = logging.getLogger(__name__)


def _text_key(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


class EmbeddingCache:
    def __init__(self, db, embedder: Embedder, flush_every: int = 1024):
        self.db = db
        self.embedder = embedder
        self.flush_every = flush_every
        # One table per model: vectors from different models must never mix.
        self.table_name = "embcache_" + re.sub(r"[^a-z0-9]+", "_", embedder.name.lower()).strip("_")
        self._vectors: dict[str, np.ndarray] = {}
        if self._exists():
            data = self.db.open_table(self.table_name).to_arrow()
            keys = data.column("key").to_pylist()
            # Read vectors as one contiguous array straight from Arrow. Going through to_pylist() makes a
            # Python float object per dimension (~4 GB for 80k x 1536) and got ingest OOM-killed.
            col = data.column("vector").combine_chunks()
            vecs = col.flatten().to_numpy(zero_copy_only=False).astype(np.float32, copy=False)
            vecs = vecs.reshape(len(keys), -1)
            self._vectors = dict(zip(keys, vecs))  # rows are views into ``vecs``, not copies
            log.info("embedding cache %s: %d vectors on disk", self.table_name, len(self._vectors))

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        """Vectors for ``texts``, embedding only those not already cached (and persisting them)."""
        keys = [_text_key(t) for t in texts]
        missing = list(dict.fromkeys(k for k in keys if k not in self._vectors))
        if missing:
            text_of = dict(zip(keys, texts))
            for i in range(0, len(missing), self.flush_every):
                batch = missing[i : i + self.flush_every]
                vectors = self.embedder.embed_documents([text_of[k] for k in batch])
                self._persist(batch, vectors)
        return np.stack([self._vectors[k] for k in keys])

    def _exists(self) -> bool:
        try:
            self.db.open_table(self.table_name)
            return True
        except (ValueError, FileNotFoundError):
            return False

    def _persist(self, keys: list[str], vectors: np.ndarray) -> None:
        rows = [{"key": k, "vector": v} for k, v in zip(keys, vectors)]
        if self._exists():
            self.db.open_table(self.table_name).add(rows)
        else:
            self.db.create_table(self.table_name, rows)
        self._vectors.update(zip(keys, vectors))
