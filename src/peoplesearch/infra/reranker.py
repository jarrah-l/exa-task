"""Cross-encoder reranking through OpenRouter's ``/rerank`` endpoint.

Implements ``core.interfaces.Scorer``: given a query and candidate texts, return one relevance score
per text, in input order. Errors and timeouts raise; the caller decides how to degrade.
"""

from __future__ import annotations

import httpx


class OpenRouterReranker:
    def __init__(self, model: str, api_key: str, base_url: str = "https://openrouter.ai/api/v1",
                 timeout: float = 5.0):
        self.model = model
        self._url = base_url.rstrip("/") + "/rerank"
        self._client = httpx.AsyncClient(timeout=timeout, headers={"Authorization": f"Bearer {api_key}"})

    async def score(self, query: str, documents: list[str]) -> list[float]:
        if not documents:
            return []
        resp = await self._client.post(self._url, json={"model": self.model, "query": query,
                                                        "documents": documents})
        resp.raise_for_status()
        return parse_scores(resp.json(), len(documents))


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
