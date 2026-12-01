"""Embedding backends. All return L2-normalised float32 vectors so dot product == cosine."""

from __future__ import annotations

import threading
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from functools import lru_cache
from typing import Sequence

import numpy as np


def _normalise(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    return v / np.clip(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12, None)


def _query_key(text: str) -> str:
    # Case and spacing barely move an embedding, so "Sales Leaders" reuses "sales leaders".
    return " ".join(text.lower().split())


class FastEmbedEmbedder:
    """Local ONNX model (default BAAI/bge-small-en-v1.5): ~10–30 ms per query on a laptop CPU, no network."""

    def __init__(self, model: str, workers: int = 1, batch_size: int = 32):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(model)
        self.name = model
        self.workers = max(1, workers)
        self.batch_size = batch_size
        self.dim = len(next(iter(self.model.embed(["probe"]))))

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        # Never parallel=0 (one process per core): on a many-core laptop that multiplies model and
        # activation memory by the core count and exhausted 30 GB of RAM in practice.
        parallel = self.workers if self.workers > 1 and len(texts) > 2000 else None
        return _normalise(np.stack(list(self.model.embed(list(texts), batch_size=self.batch_size, parallel=parallel))))

    @lru_cache(maxsize=4096)
    def embed_query(self, text: str) -> np.ndarray:
        return _normalise(next(iter(self.model.query_embed(text))))


class WordLlamaEmbedder:
    """Static token-embedding model whose weights ship in the wheel. Sub-millisecond and fully offline,
    but noticeably weaker than a transformer; meant for tests and air-gapped environments."""

    def __init__(self) -> None:
        from pathlib import Path

        import wordllama
        from wordllama import WordLlama

        self.model = WordLlama.load(cache_dir=Path(wordllama.__file__).parent, disable_download=True)
        self.name = "wordllama-l2-supercat"
        self.dim = int(self.model.embed(["probe"]).shape[1])

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        return _normalise(self.model.embed(list(texts)))

    def embed_query(self, text: str) -> np.ndarray:
        return _normalise(self.model.embed([text])[0])


class OpenAIEmbedder:
    """Any OpenAI-compatible embeddings endpoint (OpenAI itself, or OpenRouter's ``openai/...`` models).

    Ingest sends request batches concurrently, so 5k profiles take seconds rather than minutes of local
    CPU. Queries cost one network round trip (~100-300 ms), which the pipeline overlaps with parsing.
    """

    def __init__(self, model: str, base_url: str, api_key: str, concurrency: int = 8, request_batch: int = 256):
        from openai import OpenAI

        self.client = OpenAI(base_url=base_url, api_key=api_key, timeout=30.0, max_retries=3)
        self.model = model
        self.name = f"openai-{model}"
        self.concurrency = max(1, concurrency)
        self.request_batch = request_batch
        # Query embeddings are memoised as futures, so a search can wait on one that prefetch() started.
        self._queries: OrderedDict[str, Future] = OrderedDict()
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(4)
        self.dim = len(self.embed_query("probe"))

    def _create(self, texts: list[str]) -> list[list[float]]:
        # The API rejects empty strings, so give them a single space (they embed to "nothing" anyway).
        resp = self.client.embeddings.create(model=self.model, input=[t if t.strip() else " " for t in texts])
        return [d.embedding for d in sorted(resp.data, key=lambda d: d.index)]

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        batches = [list(texts[i : i + self.request_batch]) for i in range(0, len(texts), self.request_batch)]
        with ThreadPoolExecutor(self.concurrency) as pool:
            out = [v for batch in pool.map(self._create, batches) for v in batch]
        return _normalise(np.array(out))

    def prefetch(self, texts: Sequence[str]) -> None:
        for t in texts:
            self._query_future(t)

    def embed_query(self, text: str) -> np.ndarray:
        future = self._query_future(text)
        try:
            return future.result()
        except Exception:
            with self._lock:  # don't memoise failures
                key = _query_key(text)
                if self._queries.get(key) is future:
                    del self._queries[key]
            raise

    def _query_future(self, text: str) -> Future:
        text = _query_key(text)
        with self._lock:
            future = self._queries.get(text)
            if future is None:
                future = self._pool.submit(lambda: _normalise(np.array(self._create([text])[0])))
                self._queries[text] = future
                if len(self._queries) > 4096:
                    self._queries.popitem(last=False)
            else:
                self._queries.move_to_end(text)
            return future


def make_embedder(settings) -> "FastEmbedEmbedder | WordLlamaEmbedder | OpenAIEmbedder":
    kind = settings.embedder
    if kind == "fastembed":
        return FastEmbedEmbedder(settings.embed_model, settings.embed_workers, settings.embed_batch_size)
    if kind == "wordllama":
        return WordLlamaEmbedder()
    if kind == "openai":
        key = settings.resolved_embed_key()
        if not key:
            raise RuntimeError("PS_EMBEDDER=openai needs an API key (PS_EMBED_API_KEY_FILE or the LLM key)")
        return OpenAIEmbedder(settings.embed_model, settings.resolved_embed_base_url(), key,
                              settings.embed_concurrency, settings.embed_request_batch)
    raise ValueError(f"unknown embedder {kind!r}")
