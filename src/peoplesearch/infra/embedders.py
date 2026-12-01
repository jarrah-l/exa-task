"""Embedding backends. All return L2-normalised float32 vectors so dot product == cosine."""

from __future__ import annotations

from functools import lru_cache
from typing import Sequence

import numpy as np


def _normalise(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    return v / np.clip(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12, None)


class FastEmbedEmbedder:
    """Local ONNX model (default BAAI/bge-small-en-v1.5): ~10–30 ms per query on a laptop CPU, no network."""

    def __init__(self, model: str):
        from fastembed import TextEmbedding

        self.model = TextEmbedding(model)
        self.dim = len(next(iter(self.model.embed(["probe"]))))

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        # parallel=0: fastembed shards large inputs across one ONNX worker process per CPU core.
        # Below a few thousand texts the process start-up costs more than it saves.
        parallel = 0 if len(texts) > 2000 else None
        return _normalise(np.stack(list(self.model.embed(list(texts), batch_size=256, parallel=parallel))))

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
        self.dim = int(self.model.embed(["probe"]).shape[1])

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        return _normalise(self.model.embed(list(texts)))

    def embed_query(self, text: str) -> np.ndarray:
        return _normalise(self.model.embed([text])[0])


class OpenAIEmbedder:
    """Any OpenAI-compatible embeddings endpoint. Adds a network round trip per query."""

    def __init__(self, client, model: str = "text-embedding-3-small"):
        self.client = client
        self.model = model
        self.dim = len(self.embed_query("probe"))

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        out = []
        for i in range(0, len(texts), 512):
            resp = self.client.embeddings.create(model=self.model, input=list(texts[i : i + 512]))
            out.extend(d.embedding for d in resp.data)
        return _normalise(np.array(out))

    @lru_cache(maxsize=4096)
    def embed_query(self, text: str) -> np.ndarray:
        return _normalise(np.array(self.client.embeddings.create(model=self.model, input=[text]).data[0].embedding))


def make_embedder(kind: str, model: str, openai_client=None):
    if kind == "fastembed":
        return FastEmbedEmbedder(model)
    if kind == "wordllama":
        return WordLlamaEmbedder()
    if kind == "openai":
        return OpenAIEmbedder(openai_client, model)
    raise ValueError(f"unknown embedder {kind!r}")
