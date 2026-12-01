"""Ingest: raw corpus files → graph (Neo4j), text collections (LanceDB) and gazetteer, in one pass.

Ingest is a full rebuild. A small manifest records what was built from which inputs, so startup can
skip it when nothing changed (``ingest --if-needed``).
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from peoplesearch.infra.embedding_cache import EmbeddingCache
from peoplesearch.infra.lance_store import LanceTextStore
from peoplesearch.infra.neo4j_client import Neo4jClient

from ..catalog import CATALOG, COMPANY_COLLECTION, PERSON_COLLECTION
from .. import coverage
from ..gazetteer import Gazetteer
from ..graph import PeopleGraph
from . import vocabularies
from .records import load_corpus

log = logging.getLogger(__name__)
MANIFEST = "manifest.json"
# Bump when ingest changes what it writes (records, graph schema, chunking), so `ingest --if-needed`
# rebuilds. Re-embedding is cheap after a bump because unchanged texts come from the embedding cache.
# 2: duplicate profiles collapsed / person chunks carry is_current (two branches, both "2"); 3: both.
# 5: company tags + value vocabularies, field_stats.json, years_experience.
INGEST_VERSION = 5


def input_fingerprint(data_dir: Path, embedder_id: str) -> str:
    h = hashlib.sha256(f"{INGEST_VERSION}:{embedder_id}".encode())
    for f in sorted(list(data_dir.glob("*.jsonl")) + list(data_dir.glob("*.zip"))):
        st = f.stat()
        h.update(f"{f.name}:{st.st_size}:{int(st.st_mtime)}".encode())
    return h.hexdigest()[:16]


def is_current(index_dir: Path, fingerprint: str, neo4j: Neo4jClient) -> bool:
    manifest = index_dir / MANIFEST
    if not manifest.exists() or json.loads(manifest.read_text()).get("fingerprint") != fingerprint:
        return False
    # The graph lives in a separate container/volume that may have been wiped independently.
    return bool(neo4j.read("MATCH (p:Person) RETURN count(p) AS n")[0]["n"])


def run_ingest(data_dir: Path, index_dir: Path, neo4j: Neo4jClient, text: LanceTextStore, fingerprint: str) -> dict:
    t0 = time.perf_counter()
    log.info("ingest: reading corpus from %s", data_dir)
    corpus = load_corpus(data_dir)
    log.info("corpus parsed in %.1fs", time.perf_counter() - t0)
    if not corpus.people:
        raise SystemExit(f"No people*.jsonl found in {data_dir} (or in a zip there)")
    log.info("loaded corpus: %d people, %d companies, %d positions", len(corpus.people),
             len(corpus.companies), len(corpus.positions))

    # The graph load is mostly waiting on Neo4j and the text index is mostly CPU (embedding), so they
    # overlap well: load the graph on a worker thread while embedding on this one.
    with ThreadPoolExecutor(max_workers=1) as pool:
        t_graph = time.perf_counter()
        graph_job = pool.submit(PeopleGraph(neo4j).load, corpus)
        stats: dict = {"text": {
            PERSON_COLLECTION: text.build_collection(PERSON_COLLECTION, corpus.person_chunks),
            COMPANY_COLLECTION: text.build_collection(COMPANY_COLLECTION, corpus.company_docs),
        }}
        log.info("text indexed in %.1fs: %s", time.perf_counter() - t_graph, stats["text"])
        stats["graph"] = graph_job.result()
        log.info("graph loaded: %s", stats["graph"])
    Gazetteer.build(corpus).save(index_dir / "gazetteer.json")
    coverage.save(coverage.compute(corpus), index_dir)
    coverage.save_stats(coverage.field_stats(corpus), index_dir)
    # After the text index, so two embedding caches never write the same table at once.
    stats["vocabularies"] = vocabularies.build_all(corpus, CATALOG, EmbeddingCache(text.db, text.embedder), index_dir)

    stats["seconds"] = round(time.perf_counter() - t0, 1)
    (index_dir / MANIFEST).write_text(json.dumps({"fingerprint": fingerprint, **stats}, indent=2))
    return stats
