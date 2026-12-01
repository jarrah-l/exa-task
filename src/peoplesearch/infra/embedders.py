"""Embeddings: OpenAI text-embedding-3-small (directly or via OpenRouter). Vectors are L2-normalised float32,
so dot product == cosine. There is deliberately no local/offline embedder: every embedding in the system
(ingest, queries, evals) comes from the same model."""

from __future__ import annotations

import threading
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Sequence

import numpy as np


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


def make_embedder(settings) -> OpenAIEmbedder:
    if settings.embedder != "openai":
        raise ValueError(f"unknown embedder {settings.embedder!r}: only 'openai' is supported")
    key = settings.resolved_embed_key()
    if not key:
        raise RuntimeError("embeddings need an API key (PS_EMBED_API_KEY_FILE or the LLM key)")
    return OpenAIEmbedder(settings.embed_model, settings.resolved_embed_base_url(), key,
                          settings.embed_concurrency, settings.embed_request_batch)
