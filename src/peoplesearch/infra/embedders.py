"""Embeddings via OpenAI text-embedding-3-small (direct or through OpenRouter).

Vectors are L2-normalised float32, so dot product == cosine. Other backends can implement the
``core.interfaces.Embedder`` protocol; this is the only one shipped, so every index and every reported
number uses the same model.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Sequence

import numpy as np

from peoplesearch.infra.disk_cache import DiskCache, cache_key


def _normalise(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    return v / np.clip(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12, None)


def _query_key(text: str) -> str:
    # Case and spacing barely move an embedding, so "Sales Leaders" reuses "sales leaders".
    return " ".join(text.lower().split())


class OpenAIEmbedder:
    """Any OpenAI-compatible embeddings endpoint (OpenAI itself, or OpenRouter's ``openai/...`` models).

    Ingest sends request batches concurrently, so 5k profiles take seconds rather than minutes of local
    CPU. Queries cost one network round trip (~100-300 ms), which the pipeline overlaps with parsing.
    """

    def __init__(self, model: str, base_url: str, api_key: str, concurrency: int = 8, request_batch: int = 256,
                 disk_cache: DiskCache | None = None):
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
        self._disk = disk_cache  # survives restarts: a query text is embedded at most once, ever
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

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        """Query embeddings for several texts with one API call for those not already cached."""
        keys = [_query_key(t) for t in texts]
        vectors: dict[str, np.ndarray] = {}
        for k in dict.fromkeys(keys):
            future = self._queries.get(k)
            if future is not None and future.done() and not future.exception():
                vectors[k] = future.result()
            elif self._disk is not None and (hit := self._disk.get(cache_key(self.model, k))) is not None:
                vectors[k] = np.frombuffer(hit, dtype=np.float32)
        missing = [k for k in dict.fromkeys(keys) if k not in vectors]
        if missing:
            for k, v in zip(missing, _normalise(np.array(self._create(missing)))):
                vectors[k] = v
                if self._disk is not None:
                    self._disk.put(cache_key(self.model, k), v.tobytes())
        return np.stack([vectors[k] for k in keys])

    def _embed_one(self, text: str) -> np.ndarray:
        key = cache_key(self.model, text)
        if self._disk is not None and (hit := self._disk.get(key)) is not None:
            return np.frombuffer(hit, dtype=np.float32)
        vector = _normalise(np.array(self._create([text])[0]))
        if self._disk is not None:
            self._disk.put(key, vector.tobytes())
        return vector

    def _query_future(self, text: str) -> Future:
        text = _query_key(text)
        with self._lock:
            future = self._queries.get(text)
            if future is None:
                future = self._pool.submit(self._embed_one, text)
                self._queries[text] = future
                if len(self._queries) > 4096:
                    self._queries.popitem(last=False)
            else:
                self._queries.move_to_end(text)
            return future


def make_embedder(settings) -> OpenAIEmbedder:
    key = settings.resolved_embed_key()
    if not key:
        raise RuntimeError("embeddings need an API key: PS_EMBED_API_KEY_FILE, or the LLM key file")
    return OpenAIEmbedder(settings.embed_model, settings.resolved_embed_base_url(), key,
                          settings.embed_concurrency, settings.embed_request_batch,
                          disk_cache=DiskCache(settings.api_cache_path, "query_embeddings"))
