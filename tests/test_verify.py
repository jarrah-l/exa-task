"""Rerank (verification) stage: blending, fallbacks, cost/cache reporting, score cache. Fake scorer, no network."""

import asyncio

import pytest

from peoplesearch.core.interfaces import Scored
from peoplesearch.core.ranking import Fused
from peoplesearch.core.verify import Verifier
from peoplesearch.domain.people.graph import company_card, person_card
from peoplesearch.infra.reranker import CachedScorer, parse_scores


class FakeScorer:
    def __init__(self, scores=None, delay=0.0, error=None, cost=None):
        self.scores, self.delay, self.error, self.cost, self.calls = scores or {}, delay, error, cost, []

    async def score(self, query, documents):
        self.calls.append((query, documents))
        await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return Scored([self.scores.get(d, 0.0) for d in documents], self.cost)


class MemoryCache:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, key, value):
        self.data[key] = value


async def cards(ids):
    return {i: f"card {i}" for i in ids}


def fused(*ids):
    """Candidates a, b, c... with descending fused scores."""
    return [Fused(i, 1.0 - n * 0.1, {"graph": 1.0 - n * 0.1}) for n, i in enumerate(ids)]


def rerank(verifier, candidates, remaining_ms=900):
    return asyncio.run(verifier.rerank("q", candidates, cards, remaining_ms))


def test_blend_reorders_and_reports_cost():
    scorer = FakeScorer({"card a": 0.1, "card b": 0.2, "card c": 0.9}, cost=0.0001)
    out = rerank(Verifier(scorer, weight=0.7), fused("a", "b", "c"))
    assert [c.id for c in out.fused] == ["c", "a", "b"] and out.notes == [] and out.fallback is None
    assert out.fused[0].breakdown["verify"] == 0.9 and out.fused[0].breakdown["graph"] == pytest.approx(0.8)
    assert out.docs == 3 and out.cost_usd == 0.0001
    assert scorer.calls == [("q", ["card a", "card b", "card c"])]


def test_weight_zero_keeps_fused_order_and_one_follows_verifier():
    scorer = FakeScorer({"card a": 0.0, "card b": 1.0})
    assert [c.id for c in rerank(Verifier(scorer, weight=0.0), fused("a", "b")).fused] == ["a", "b"]
    assert [c.id for c in rerank(Verifier(scorer, weight=1.0), fused("a", "b")).fused] == ["b", "a"]


def test_only_depth_candidates_are_scored_and_the_rest_follow():
    scorer = FakeScorer({"card b": 1.0})
    out = rerank(Verifier(scorer, depth=2, weight=1.0), fused("a", "b", "c"))
    assert [c.id for c in out.fused] == ["b", "a", "c"] and len(scorer.calls[0][1]) == 2


@pytest.mark.parametrize("scorer, remaining, reason", [
    (FakeScorer(delay=0.5), 300, "timeout"),
    (FakeScorer(error=RuntimeError("boom")), 900, "RuntimeError"),
    (FakeScorer(), 100, "no time left"),
])
def test_fallback_keeps_fused_order(scorer, remaining, reason):
    out = rerank(Verifier(scorer, weight=1.0), fused("a", "b"), remaining)
    assert [c.id for c in out.fused] == ["a", "b"] and out.fallback == reason
    assert out.notes == [f"verifier skipped: {reason}"]


def test_cached_scorer_only_sends_unseen_documents():
    inner = FakeScorer({"x": 0.5, "y": 0.25, "z": 1.0}, cost=0.002)
    scorer = CachedScorer(inner, "m", MemoryCache())
    first = asyncio.run(scorer.score("q", ["x", "y"]))
    second = asyncio.run(scorer.score("q", ["y", "z"]))
    assert first.scores == [0.5, 0.25] and first.cached == 0 and first.cost_usd == 0.002
    assert second.scores == [0.25, 1.0] and second.cached == 1
    assert inner.calls == [("q", ["x", "y"]), ("q", ["z"])]
    third = asyncio.run(scorer.score("q", ["x", "z"]))
    assert third.cached == 2 and third.cost_usd == 0.0 and len(inner.calls) == 2


def test_parse_scores_puts_scores_in_input_order():
    body = {"results": [{"index": 1, "relevance_score": 0.9}, {"index": 0, "relevance_score": 0.1}]}
    assert parse_scores(body, 2) == [0.1, 0.9]
    with pytest.raises(ValueError):
        parse_scores({"results": [{"index": 0, "score": 1}]}, 2)


def test_cards_render_plain_text():
    person = person_card({"person": {"name": "Ada", "headline": "Engineer", "total_months": 120},
                          "jobs": [{"title": "Staff Engineer", "company": "Stripe", "current": True, "from": 2020}],
                          "schools": [{"school": "MIT", "degree": "BS"}]})
    assert "Current: Staff Engineer at Stripe" in person and "10 years" in person and "MIT (BS)" in person
    company = company_card({"name": "Stripe", "industry": "Fintech", "employees": 8000, "founded_year": 2010})
    assert company.splitlines() == ["Stripe", "Fintech", "Headcount: 8000", "Founded 2010"]


def test_card_renderer_adds_profile_text_only():
    from peoplesearch.core.interfaces import TextHit
    from peoplesearch.domain.people.cards import CardRenderer

    class Graph:
        def cards(self, target, ids):
            return {i: f"facts {i}" for i in ids}

    class Text:
        def fetch(self, collection, ids):
            return [TextHit("p1", "p1:job", "a job", 0.0, {"kind": "position"}),
                    TextHit("p1", "p1:profile", "builds ML systems", 0.0, {"kind": "profile"})]

    assert CardRenderer(Graph(), Text())("person", ["p1", "p2"]) == {
        "p1": "facts p1\nAbout: builds ML systems", "p2": "facts p2"}


def test_max_chars_cuts_cards():
    scorer = FakeScorer()
    rerank(Verifier(scorer, max_chars=4), fused("a"))
    assert scorer.calls == [("q", ["card"])]
