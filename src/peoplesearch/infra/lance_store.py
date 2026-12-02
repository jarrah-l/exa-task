"""Hybrid (dense + BM25) text store on LanceDB.

LanceDB is embedded: tables are files under ``index_dir`` and queries run in-process, so there is no
network hop on the hot path. Each collection is a table of *chunks* with an ``entity_id`` column, so
results can be restricted to a candidate set from the graph (``restrict_ids``) as a pre-filter.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Sequence

import lancedb
import numpy as np
from lancedb.index import FTS
from lancedb.rerankers import RRFReranker

from peoplesearch.core import trace
from peoplesearch.core.interfaces import Embedder, TextHit
from peoplesearch.infra.embedding_cache import EmbeddingCache

log = logging.getLogger(__name__)

# Columns every collection has; anything else in a row is kept as metadata on hits.
BASE_COLUMNS = {"chunk_id", "entity_id", "text", "vector"}


def _sql_list(ids: Sequence[str]) -> str:
    return ", ".join("'" + str(i).replace("'", "''") + "'" for i in ids)


class LanceTextStore:
    def __init__(self, index_dir: Path, embedder: Embedder, index_cache_mb: int = 256, metadata_cache_mb: int = 64):
        index_dir.mkdir(parents=True, exist_ok=True)
        self.session = lancedb.Session(index_cache_size_bytes=index_cache_mb << 20,
                                       metadata_cache_size_bytes=metadata_cache_mb << 20)
        self.db = lancedb.connect(str(index_dir), session=self.session)
        self.embedder = embedder
        self.reranker = RRFReranker()
        self._tables: dict[str, Any] = {}

    def _table(self, name: str):
        if name not in self._tables:
            self._tables[name] = self.db.open_table(name)
        return self._tables[name]

    # ------------------------------------------------------------------ write

    def build_collection(self, name: str, rows: list[dict[str, Any]], chunk: int = 8192) -> int:
        """(Re)create a collection. Rows need chunk_id, entity_id, text; vectors are computed here.

        Rows are embedded and written in chunks so peak memory stays bounded by ``chunk`` rows'
        worth of vectors and activations, whatever the corpus size. Embeddings go through a
        persistent cache, so an interrupted ingest resumes instead of starting over.
        """
        cache = EmbeddingCache(self.db, self.embedder)
        table = None
        t0 = time.perf_counter()
        for i in range(0, len(rows), chunk):
            part = rows[i : i + chunk]
            log.info("%s: embedding %d–%d of %d (%.0fs elapsed)", name, i, min(i + chunk, len(rows)), len(rows),
                     time.perf_counter() - t0)
            vectors = cache.embed([r["text"] for r in part])
            part = [{**r, "vector": v} for r, v in zip(part, vectors)]
            if table is None:
                table = self.db.create_table(name, part, mode="overwrite")
            else:
                table.add(part)
        log.info("%s: building full-text and id indexes", name)
        table.create_index("text", config=FTS(), replace=True)
        table.create_scalar_index("entity_id", replace=True)
        self._tables.pop(name, None)
        return len(rows)

    def cache_bytes(self) -> int:
        """Bytes LanceDB currently holds in its index and metadata caches."""
        return self.session.size_bytes

    def has_collection(self, name: str) -> bool:
        return name in self.db.table_names()

    # ------------------------------------------------------------------ read

    def fetch(self, collection: str, ids: Sequence[str]) -> list[TextHit]:
        if not ids:
            return []
        rows = self._table(collection).search().where(f"entity_id IN ({_sql_list(ids)})").limit(len(ids) * 50).to_list()
        return [self._hit(r, 0.0, keep_vector=True) for r in rows]

    def embed_query(self, text: str) -> np.ndarray:
        """One query vector; waits for a prefetch of the same text instead of calling again."""
        return self.embedder.embed_query(text)

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        """Query vectors for several texts in one embedding call (cached ones are free)."""
        batched = getattr(self.embedder, "embed_queries", None)
        if batched:
            return batched(list(texts))
        return np.stack([self.embedder.embed_query(t) for t in texts])

    def prefetch(self, texts: Sequence[str]) -> None:
        prefetch = getattr(self.embedder, "prefetch", None)  # only remote embedders benefit
        if prefetch:
            prefetch([t for t in texts if t])

    @staticmethod
    def _hit(row: dict, score: float, keep_vector: bool = False) -> TextHit:
        meta = {k: v for k, v in row.items() if k not in BASE_COLUMNS and not k.startswith("_")}
        vector = np.asarray(row["vector"], dtype=np.float32) if keep_vector else None
        return TextHit(row["entity_id"], row["chunk_id"], row["text"], score, meta, vector)

    def search(
        self,
        collection: str,
        text: str,
        limit: int,
        restrict_ids: Sequence[str] | None = None,
        where: str | None = None,
        vector: np.ndarray | None = None,
        mode: str = "hybrid",
    ) -> list[TextHit]:
        filters = [where] if where else []
        if restrict_ids is not None:
            if not restrict_ids:
                return []
            filters.append(f"entity_id IN ({_sql_list(restrict_ids)})")
        where_sql = " AND ".join(f"({f})" for f in filters) or None
        if mode != "lexical" and vector is None:
            vector = self.embedder.embed_query(text)
        hits = self._run(collection, mode, text, vector, limit, where_sql)
        if trace.active():
            lists = {mode: [_trace_hit(h) for h in hits]}
            t0 = time.perf_counter()
            if mode == "hybrid":
                # Re-run each half on its own so the two lists RRF fused can be inspected (debug only).
                for half in ("vector", "lexical"):
                    lists[half] = [_trace_hit(h) for h in self._run(collection, half, text, vector, limit, where_sql)]
            trace.record("text", collection=collection, query=text, mode=mode, limit=limit,
                         where=where_sql and where_sql[:300], lists=lists,
                         debug_extra_ms=round((time.perf_counter() - t0) * 1000, 1))
        return hits

    def _run(self, collection: str, mode: str, text: str, vector: np.ndarray | None, limit: int,
             where_sql: str | None) -> list[TextHit]:
        table = self._table(collection)
        if mode == "hybrid":
            q = table.search(query_type="hybrid").vector(vector).text(text).limit(limit).rerank(self.reranker)
            score_of = lambda row: float(row["_relevance_score"])  # noqa: E731
        elif mode == "vector":
            q = table.search(vector, query_type="vector").limit(limit)
            score_of = lambda row: 1.0 / (1.0 + float(row["_distance"]))  # noqa: E731
        elif mode == "lexical":
            q = table.search(text, query_type="fts").limit(limit)
            score_of = lambda row: float(row["_score"])  # noqa: E731
        else:
            raise ValueError(f"unknown text search mode {mode!r}")
        if where_sql:
            q = q.where(where_sql, prefilter=True)
        return [self._hit(row, score_of(row)) for row in q.to_list()]

def _trace_hit(h: TextHit) -> dict:
    return {"id": h.entity_id, "name": h.meta.get("name"), "chunk_id": h.chunk_id, "kind": h.meta.get("kind"),
            "score": round(h.score, 6), "text": h.text[:240]}
