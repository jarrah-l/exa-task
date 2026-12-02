"""Ingest: raw corpus files -> graph (Neo4j), text collections (LanceDB), gazetteer and data statistics.

Ingest is a full rebuild. A small manifest records what was built from which inputs, so startup can
skip it when nothing changed (``ingest --if-needed``). What is built from what is the domain's config.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from peoplesearch.core.domain_config import DomainConfig
from peoplesearch.core.gazetteer import Gazetteer
from peoplesearch.core.ingest import stats
from peoplesearch.core.ingest.mapping import load_graph_data
from peoplesearch.core.vocab import VOCAB_DIR
from peoplesearch.core.vocab_build import write_vocabulary
from peoplesearch.domains import GAZETTEER_FILE, graph_store
from peoplesearch.infra.embedding_cache import EmbeddingCache
from peoplesearch.infra.lance_store import LanceTextStore
from peoplesearch.infra.neo4j_client import Neo4jClient

log = logging.getLogger(__name__)
MANIFEST = "manifest.json"
# Bump when ingest changes what it writes (records, graph schema, chunking), so `ingest --if-needed`
# rebuilds. Re-embedding is cheap after a bump because unchanged texts come from the embedding cache.
# 7: graph and records built from the domain config.
INGEST_VERSION = 7


def input_fingerprint(data_dir: Path, embedder_id: str, config_dir: Path | None = None) -> str:
    h = hashlib.sha256(f"{INGEST_VERSION}:{embedder_id}".encode())
    files = sorted(list(data_dir.glob("*.jsonl")) + list(data_dir.glob("*.zip")))
    for f in files:
        st = f.stat()
        h.update(f"{f.name}:{st.st_size}:{int(st.st_mtime)}".encode())
    for f in sorted(config_dir.glob("*.toml")) if config_dir else []:  # the config decides what is built
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def is_current(index_dir: Path, fingerprint: str, neo4j: Neo4jClient) -> bool:
    manifest = index_dir / MANIFEST
    if not manifest.exists() or json.loads(manifest.read_text()).get("fingerprint") != fingerprint:
        return False
    # The graph lives in a separate container/volume that may have been wiped independently.
    return bool(neo4j.read("MATCH (n) RETURN count(n) > 0 AS any")[0]["any"])


def run_ingest(config: DomainConfig, data_dir: Path, index_dir: Path, neo4j: Neo4jClient, text: LanceTextStore,
               fingerprint: str) -> dict:
    t0 = time.perf_counter()
    schema = config.schema
    log.info("ingest: reading corpus from %s", data_dir)
    data = load_graph_data(config.ingest, config.names, data_dir, schema.graph)
    log.info("corpus mapped in %.1fs: %s", time.perf_counter() - t0, data.count())
    if not any(data.nodes.get(e) for e in schema.entities):
        raise SystemExit(f"No records found in {data_dir} (or in a zip there)")

    # The graph load is mostly waiting on Neo4j and the text index is mostly CPU (embedding), so they
    # overlap well: load the graph on a worker thread while embedding on this one.
    with ThreadPoolExecutor(max_workers=1) as pool:
        t_graph = time.perf_counter()
        graph_job = pool.submit(graph_store(config, neo4j).load, data)
        result: dict = {"text": {e.collection: text.build_collection(e.collection, data.chunks.get(e.collection, []))
                                 for e in schema.entities.values()}}
        log.info("text indexed in %.1fs: %s", time.perf_counter() - t_graph, result["text"])
        result["graph"] = graph_job.result()
        log.info("graph loaded: %s", result["graph"])
    Gazetteer.build(data, schema.graph, config.names).save(index_dir / GAZETTEER_FILE)
    stats.save_coverage(stats.coverage(data, schema.catalog, schema.graph), index_dir)
    stats.save_stats(stats.field_stats(data, schema.catalog, schema.graph), index_dir)
    # After the text index, so two embedding caches never write the same table at once.
    result["vocabularies"] = build_vocabularies(data, config, EmbeddingCache(text.db, text.embedder), index_dir)

    result["seconds"] = round(time.perf_counter() - t0, 1)
    (index_dir / MANIFEST).write_text(json.dumps({"fingerprint": fingerprint, **result}, indent=2))
    return result


def build_vocabularies(data, config: DomainConfig, embedder, index_dir: Path) -> dict[str, int]:
    """Write every value vocabulary the catalog asks for under ``<index_dir>/vocab``; returns name -> size."""
    from collections import Counter

    sizes = {}
    for name, carriers in stats.vocabulary_carriers(data, config.schema.catalog, config.schema.graph).items():
        counts = Counter(v for vs in carriers for v in vs)
        sizes[name] = write_vocabulary(name, counts, embedder, index_dir / VOCAB_DIR, carriers=carriers)
    return sizes
