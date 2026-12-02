"""Memory stays flat across many distinct queries: LanceDB's index cache is bounded by config."""

import random
import string
from pathlib import Path

import pytest

from peoplesearch.infra.lance_store import LanceTextStore
from tests.test_trace import HashEmbedder

STATUS = Path("/proc/self/status")


def _rss_mb() -> float:
    line = next(l for l in STATUS.read_text().splitlines() if l.startswith("VmRSS:"))
    return int(line.split()[1]) / 1024


@pytest.mark.skipif(not STATUS.exists(), reason="reads RSS from /proc")
def test_repeated_scoped_searches_keep_memory_flat(tmp_path):
    rng = random.Random(0)
    words = ["".join(rng.choices(string.ascii_lowercase, k=6)) for _ in range(3000)]
    store = LanceTextStore(tmp_path, HashEmbedder(), index_cache_mb=1, metadata_cache_mb=1)
    store.build_collection("chunks", [
        {"chunk_id": f"c{i}", "entity_id": f"e{i // 4}", "text": " ".join(rng.choices(words, k=30))}
        for i in range(20_000)
    ])

    def query() -> None:
        ids = [f"e{x}" for x in rng.sample(range(5_000), 1_000)]
        store.search("chunks", " ".join(rng.choices(words, k=3)), limit=500, restrict_ids=ids)

    for _ in range(10):  # warm-up: allocator pools and one-off index loads
        query()
    start = _rss_mb()
    for _ in range(60):
        query()
    assert store.cache_bytes() <= 3 << 20
    assert _rss_mb() - start < 60, "RSS grew across repeated distinct queries"
