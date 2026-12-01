"""Verification (reranking): rescore the fused top candidates against the original query with a cross-encoder.

Retrieval ranks by rank-fused signals; a cross-encoder reads the query together with each candidate's
facts and judges the pair directly, which catches near misses retrieval cannot see. It is optional and
bounded by the request's latency budget: if it is late or fails, the fused order stands.

Which model, how many candidates (depth) and how much the verifier's score counts against the fused
score (weight) are ``VerifyOptions``: server defaults that a request may override, so evals can compare
rerank models side by side on one running service.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, replace
from typing import Awaitable, Callable

from . import trace
from .interfaces import Scored, Scorer
from .ranking import Fused

# Time held back from the verifier for building and serialising the response.
SAFETY_MARGIN_MS = 50
# With less than this left, a rerank call cannot plausibly finish.
MIN_BUDGET_MS = 150

CardLoader = Callable[[list[str]], Awaitable[dict[str, str]]]


@dataclass(frozen=True)
class VerifyOptions:
    enabled: bool = False
    model: str = "mongodb/rerank-3-lite"
    depth: int = 50  # fused candidates rescored
    weight: float = 0.5  # share of the blended score taken from the verifier (1.0 = verifier order only)
    max_chars: int | None = None  # cut each card to this many characters (fewer tokens, faster); None = whole card


@dataclass
class Verified:
    fused: list[Fused]
    notes: list[str]
    ms: float = 0.0
    docs: int = 0  # candidates sent to the verifier
    cached_docs: int = 0  # of those, scores answered from the disk cache
    cost_usd: float | None = None  # what the scorer reported for this call, if anything
    fallback: str | None = None  # why the fused order was kept, if it was


def _min_max(values: list[float]) -> list[float]:
    low, high = min(values), max(values)
    return [(v - low) / (high - low) if high > low else 0.0 for v in values]


class Verifier:
    def __init__(self, scorer: Scorer, depth: int = 50, weight: float = 0.5, margin_ms: float = SAFETY_MARGIN_MS,
                 min_budget_ms: float = MIN_BUDGET_MS, max_chars: int | None = None):
        self.scorer = scorer
        self.max_chars = max_chars
        self.depth = depth
        self.weight = weight
        self.margin_ms = margin_ms
        self.min_budget_ms = min_budget_ms

    async def rerank(self, query: str, fused: list[Fused], load_cards: CardLoader, remaining_ms: float) -> Verified:
        """Blend verifier and fused scores for the top ``depth`` candidates; ``remaining_ms`` is the request's
        budget left. Candidates beyond ``depth`` keep their order after the verified ones."""
        budget_ms = remaining_ms - self.margin_ms
        if budget_ms < self.min_budget_ms:
            return self._fallback(fused, "no time left", 0.0)
        head, tail = fused[: self.depth], fused[self.depth:]
        t0 = time.perf_counter()
        try:
            scored = await asyncio.wait_for(self._score(query, head, load_cards), budget_ms / 1000)
        except asyncio.TimeoutError:
            return self._fallback(fused, "timeout", t0)
        except Exception as e:  # any failure of the scorer or the card lookup must leave search working
            return self._fallback(fused, type(e).__name__, t0)
        ms = round((time.perf_counter() - t0) * 1000, 1)

        blended = [self.weight * v + (1 - self.weight) * f
                   for v, f in zip(_min_max(scored.scores), _min_max([c.score for c in head]))]
        rescored = [replace(c, score=b, breakdown={**c.breakdown, "verify": raw})
                    for c, b, raw in zip(head, blended, scored.scores)]
        rescored.sort(key=lambda c: c.score, reverse=True)  # stable: ties keep the fused order
        trace.record("verify", weight=self.weight, ms=ms, cached=scored.cached,
                     scores={c.id: round(c.breakdown["verify"], 4) for c in rescored})
        return Verified(rescored + tail, [], ms, len(head), scored.cached, scored.cost_usd)

    def _fallback(self, fused: list[Fused], reason: str, t0: float) -> Verified:
        ms = round((time.perf_counter() - t0) * 1000, 1) if t0 else 0.0
        return Verified(fused, [f"verifier skipped: {reason}"], ms, fallback=reason)

    async def _score(self, query: str, candidates: list[Fused], load_cards: CardLoader) -> Scored:
        cards = await load_cards([c.id for c in candidates])
        result = await self.scorer.score(query, [cards.get(c.id, "")[: self.max_chars] for c in candidates])
        scored = result if isinstance(result, Scored) else Scored(list(result))
        if len(scored.scores) != len(candidates):
            raise ValueError("scorer returned the wrong number of scores")
        return scored
