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

from peoplesearch.core.interfaces import Embedder, TextHit
from peoplesearch.infra.embedding_cache import EmbeddingCache

log = logging.getLogger(__name__)

# Rows per IVF partition of the vector index; with LanceDB's default of 20 probes this searches
# every partition of our ~50k-row tables, so results match a flat scan while memory stays flat.
ROWS_PER_PARTITION = 4096
# Up to this many graph candidates, dense search skips the index and scans their rows exactly.
EXACT_SEARCH_MAX_IDS = 5000

# Columns every collection has; anything else in a row is kept as metadata on hits.
BASE_COLUMNS = {"chunk_id", "entity_id", "text", "vector"}


def _sql_list(ids: Sequence[str]) -> str:
    return ", ".join("'" + str(i).replace("'", "''") + "'" for i in ids)


class LanceTextStore:
    def __init__(self, index_dir: Path, embedder: Embedder):
        index_dir.mkdir(parents=True, exist_ok=True)
        self.db = lancedb.connect(str(index_dir))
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
        log.info("%s: building full-text, id and vector indexes", name)
        table.create_index("text", config=FTS(), replace=True)
        table.create_scalar_index("entity_id", replace=True)
        # Without a vector index every dense query scans all vectors (~330 MB for the person chunks),
        # which ratcheted the API's memory up until it was OOM-killed under sustained load.
        table.create_index(index_type="IVF_HNSW_SQ", vector_column_name="vector", replace=True,
                           num_partitions=max(1, len(rows) // ROWS_PER_PARTITION))
        self._tables.pop(name, None)
        return len(rows)

    def has_collection(self, name: str) -> bool:
        return name in self.db.table_names()

    # ------------------------------------------------------------------ read

    def fetch(self, collection: str, ids: Sequence[str]) -> list[TextHit]:
        if not ids:
            return []
        rows = self._table(collection).search().where(f"entity_id IN ({_sql_list(ids)})").limit(len(ids) * 50).to_list()
        return [self._hit(r, 0.0, keep_vector=True) for r in rows]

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
        table = self._table(collection)
        if mode != "lexical" and vector is None:
            vector = self.embedder.embed_query(text)
        if mode == "hybrid":
            q = (
                table.search(query_type="hybrid")
                .vector(vector)
                .text(text)
                .limit(limit)
                .rerank(self.reranker)
            )
            score_of = lambda row: float(row["_relevance_score"])  # noqa: E731
        elif mode == "vector":
            q = table.search(vector, query_type="vector").limit(limit)
            score_of = lambda row: 1.0 / (1.0 + float(row["_distance"]))  # noqa: E731
        elif mode == "lexical":
            q = table.search(text, query_type="fts").limit(limit)
            score_of = lambda row: float(row["_score"])  # noqa: E731
        else:
            raise ValueError(f"unknown text search mode {mode!r}")
        if mode != "lexical" and restrict_ids is not None and len(restrict_ids) <= EXACT_SEARCH_MAX_IDS:
            # A small candidate set from the graph: scan just those rows exactly. An approximate index
            # can miss rows when a filter removes most of its neighbours.
            q = q.bypass_vector_index()
        if filters:
            q = q.where(" AND ".join(f"({f})" for f in filters), prefilter=True)
        # Leave the vector column out of results: hits never need it and it is 6 KB a row.
        q = q.select(self._columns(collection))
        return [self._hit(row, score_of(row)) for row in q.to_list()]

    def _columns(self, collection: str) -> list[str]:
        return [c for c in self._table(collection).schema.names if c != "vector"]
