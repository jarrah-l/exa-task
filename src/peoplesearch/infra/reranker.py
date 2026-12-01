"""Cross-encoder reranking through OpenRouter's ``/rerank`` endpoint, with a persistent score cache.

Both classes implement ``core.interfaces.Scorer``: given a query and candidate texts, return one
relevance score per text, in input order. Errors and timeouts raise; the caller decides how to degrade.
"""

from __future__ import annotations

import struct

import httpx

from peoplesearch.core.interfaces import KeyValueCache, Scored, Scorer

from .disk_cache import cache_key


class OpenRouterReranker:
    def __init__(self, model: str, api_key: str, base_url: str = "https://openrouter.ai/api/v1",
                 timeout: float = 5.0, client: httpx.AsyncClient | None = None):
        self.model = model
        self._url = base_url.rstrip("/") + "/rerank"
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._headers = {"Authorization": f"Bearer {api_key}"}

    async def score(self, query: str, documents: list[str]) -> Scored:
        if not documents:
            return Scored([])
        resp = await self._client.post(self._url, headers=self._headers,
                                       json={"model": self.model, "query": query, "documents": documents})
        resp.raise_for_status()
        body = resp.json()
        cost = (body.get("usage") or {}).get("cost")
        return Scored(parse_scores(body, len(documents)), float(cost) if cost is not None else None)


def parse_scores(body: dict, n: int) -> list[float]:
    """Scores in input order from a rerank response (providers differ: ``results``/``data``,
    ``relevance_score``/``score``)."""
    rows = body.get("results") or body.get("data") or []
    scores: list[float | None] = [None] * n
    for row in rows:
        value = row["relevance_score"] if "relevance_score" in row else row["score"]
        scores[row["index"]] = float(value)
    if any(s is None for s in scores):
        raise ValueError(f"rerank returned {len(rows)} scores for {n} documents")
    return scores  # type: ignore[return-value]


class CachedScorer:
    """Caches each (model, query, document) score on disk, so repeated searches and evals never pay twice.

    Cross-encoders score every (query, document) pair independently, so scores are cached per document:
    a deeper rerank or a slightly different candidate list only sends the documents not seen before.
    """

    def __init__(self, inner: Scorer, model: str, cache: KeyValueCache):
        self.inner = inner
        self.model = model
        self.cache = cache

    async def score(self, query: str, documents: list[str]) -> Scored:
        keys = [cache_key("rerank", self.model, query, doc) for doc in documents]
        scores: list[float | None] = []
        for key in keys:
            hit = self.cache.get(key)
            scores.append(struct.unpack("d", hit)[0] if hit is not None else None)
        missing = [i for i, s in enumerate(scores) if s is None]
        cost = 0.0
        if missing:
            fresh = await self.inner.score(query, [documents[i] for i in missing])
            fresh = fresh if isinstance(fresh, Scored) else Scored(list(fresh))
            for i, value in zip(missing, fresh.scores):
                scores[i] = value
                self.cache.put(keys[i], struct.pack("d", value))
            cost = fresh.cost_usd
        return Scored(scores, cost, cached=len(documents) - len(missing))  # type: ignore[arg-type]
