"""Verification stage: blending, fallbacks, skip rule, depth/cut, API parameter, cards. Fake scorer, no network."""

import asyncio

import pytest

from peoplesearch.core.catalog import Backend, FieldCatalog, FieldKind, FieldSpec
from peoplesearch.core.domain import Domain, EntitySpec
from peoplesearch.core.executor import Executor
from peoplesearch.core.interfaces import GraphHit, Scored
from peoplesearch.core.pipeline import SearchPipeline
from peoplesearch.core.plan import Constraint, Op, QueryPlan
from peoplesearch.core.ranking import Fused
from peoplesearch.core.routing import ExecutionPlan
from peoplesearch.core.verify import RerankOverrides, Verifier, needs_verification
from people_domain import CONFIG
from peoplesearch.infra.reranker import CachedScorer, parse_scores


class FakeScorer:
    def __init__(self, scores=None, delay=0.0, error=None):
        self.scores, self.delay, self.error, self.calls = scores or {}, delay, error, []

    async def score(self, query, documents):
        self.calls.append((query, documents))
        await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return [self.scores.get(d, 0.0) for d in documents]


async def cards(ids):
    return {i: f"card {i}" for i in ids}


def fused(*ids):
    """Candidates a, b, c... with descending fused scores."""
    return [Fused(i, 1.0 - n * 0.1, {"graph": 1.0 - n * 0.1}) for n, i in enumerate(ids)]


def rerank(verifier, candidates, remaining_ms=900):
    return asyncio.run(verifier.rerank("q", candidates, cards, remaining_ms))


def test_blend_reorders_and_records_breakdown():
    scorer = FakeScorer({"card a": 0.1, "card b": 0.2, "card c": 0.9})
    out = rerank(Verifier(scorer, weight=0.7), fused("a", "b", "c"))
    assert [c.id for c in out.fused] == ["c", "a", "b"] and out.notes == []
    assert out.fused[0].breakdown["verify"] == 0.9 and out.fused[0].breakdown["graph"] == pytest.approx(0.8)
    assert scorer.calls == [("q", ["card a", "card b", "card c"])]


def test_weight_zero_keeps_fused_order_and_one_follows_verifier():
    scorer = FakeScorer({"card a": 0.0, "card b": 1.0})
    assert [c.id for c in rerank(Verifier(scorer, weight=0.0), fused("a", "b")).fused] == ["a", "b"]
    assert [c.id for c in rerank(Verifier(scorer, weight=1.0), fused("a", "b")).fused] == ["b", "a"]


def test_ties_keep_fused_order():
    out = rerank(Verifier(FakeScorer(), weight=1.0), fused("a", "b", "c"))
    assert [c.id for c in out.fused] == ["a", "b", "c"]


def test_timeout_keeps_order_and_notes():
    out = rerank(Verifier(FakeScorer({"card b": 1.0}, delay=1.0)), fused("a", "b"), remaining_ms=300)
    assert [c.id for c in out.fused] == ["a", "b"] and out.notes == ["verifier skipped: timeout"]
    assert "verify" not in out.fused[0].breakdown


def test_scorer_error_keeps_order_and_notes():
    out = rerank(Verifier(FakeScorer(error=RuntimeError("boom"))), fused("a", "b"))
    assert [c.id for c in out.fused] == ["a", "b"] and out.notes == ["verifier skipped: RuntimeError"]


def test_no_time_left_skips_without_calling_scorer():
    scorer = FakeScorer()
    out = rerank(Verifier(scorer), fused("a", "b"), remaining_ms=180)  # 180 - 50 margin < 150
    assert out.notes == ["verifier skipped: no time left"] and scorer.calls == []


def test_only_depth_candidates_are_rescored():
    scorer = FakeScorer({"card b": 1.0})
    out = rerank(Verifier(scorer, depth=2, weight=1.0), fused("a", "b", "c"))
    assert [c.id for c in out.fused] == ["b", "a", "c"] and len(scorer.calls[0][1]) == 2


# ---------------------------------------------------------------- skip rule

CATALOG = FieldCatalog.of(
    FieldSpec("employer", Backend.GRAPH, "", (Op.IN,), ("person",), kind=FieldKind.ENTITY),
    FieldSpec("years", Backend.GRAPH, "", (Op.RANGE,), ("person",), kind=FieldKind.NUMBER),
    FieldSpec("industry", Backend.GRAPH, "", (Op.MATCH,), ("person",), kind=FieldKind.TAGS),
    FieldSpec("seniority", Backend.GRAPH, "", (Op.IN,), ("person",), kind=FieldKind.CLOSED),
)


def c(field_name):
    return Constraint(field=field_name, op=Op.IN, value=["x"])


@pytest.mark.parametrize("graph,text,expected", [
    (["employer", "years"], None, False),  # only exact lookups
    (["employer"], "backend engineer", True),  # free text
    (["employer", "industry"], None, True),
    (["seniority"], None, True),
    ([], None, False),
])
def test_skip_rule(graph, text, expected):
    ex = ExecutionPlan(target="person", graph=[c(f) for f in graph], text_query=text)
    assert needs_verification(ex, CATALOG) is expected


# ---------------------------------------------------------------- pipeline

class Graph:
    def __init__(self):
        self.described = []

    def find(self, target, constraints, limit):
        return [GraphHit(f"p{i}") for i in range(10)]

    def describe(self, target, ids):
        self.described.append(list(ids))
        return {i: {"name": i} for i in ids}

    def cards(self, target, ids):
        return {i: f"card {i}" for i in ids}


class Parser:
    name = "fixed"

    def __init__(self, field_name):
        self.field_name = field_name

    async def parse(self, query, target=None):
        return QueryPlan(query=query, target="person", constraints=[c(self.field_name)])


class Resolver:
    def resolve(self, plan):
        return plan


def make_pipeline(scorer, field_name="seniority", **kwargs):
    graph = Graph()
    domain = Domain(name="t", catalog=CATALOG, entities={"person": EntitySpec("person", "people", "people")},
                    default_target="person", graph=graph, text=None, resolver=Resolver())
    pipeline = SearchPipeline(domain, Parser(field_name), Executor(domain),
                              verifier=Verifier(scorer, depth=6, weight=1.0), **kwargs)
    return pipeline, graph


def test_pipeline_verifies_top_depth_then_cuts_to_k():
    scorer = FakeScorer({"card p5": 1.0})
    pipeline, graph = make_pipeline(scorer)
    resp = asyncio.run(pipeline.search("q", k=3, verify=True, debug=True))
    assert [r.id for r in resp.results][0] == "p5" and len(resp.results) == 3
    assert len(scorer.calls[0][1]) == 6  # depth, not k
    assert graph.described[0] == ["p5", "p0", "p1"]  # only the final k are described
    assert resp.results[0].score_breakdown["verify"] == 1.0
    assert any(e["stage"] == "verify" and "p5" in e["scores"] for e in resp.trace)


def test_pipeline_off_by_default_and_skipped_for_exact_queries():
    scorer = FakeScorer()
    pipeline, _ = make_pipeline(scorer)
    resp = asyncio.run(pipeline.search("q", k=3))
    assert scorer.calls == [] and [r.id for r in resp.results] == ["p0", "p1", "p2"]
    exact, _ = make_pipeline(scorer, field_name="employer")
    asyncio.run(exact.search("q", k=3, verify=True))
    assert scorer.calls == []


def test_pipeline_verify_default_and_missing_verifier():
    scorer = FakeScorer()
    pipeline, _ = make_pipeline(scorer, verify_default=True)
    asyncio.run(pipeline.search("q", k=3))
    assert len(scorer.calls) == 1
    asyncio.run(pipeline.search("q", k=3, verify=False))
    assert len(scorer.calls) == 1
    pipeline.verifier = None
    resp = asyncio.run(pipeline.search("q", k=3, verify=True))
    assert "verifier skipped: not configured" in resp.notes


def test_pipeline_timeout_falls_back_to_fused_order():
    pipeline, _ = make_pipeline(FakeScorer({"card p5": 1.0}, delay=2.0), total_deadline_ms=400)
    resp = asyncio.run(pipeline.search("q", k=3, verify=True))
    assert [r.id for r in resp.results] == ["p0", "p1", "p2"]
    assert "verifier skipped: timeout" in resp.notes


def test_pipeline_minimum_budget_lets_a_late_verifier_finish():
    # Nothing is left of a 1 ms budget, but the verifier is guaranteed 500 ms and needs 100.
    pipeline, _ = make_pipeline(FakeScorer({"card p5": 1.0}, delay=0.1), total_deadline_ms=1, verify_min_ms=500)
    resp = asyncio.run(pipeline.search("q", k=3, verify=True))
    assert resp.results[0].id == "p5" and not any("skipped" in n for n in resp.notes)


# ---------------------------------------------------------------- API param

def test_api_passes_verify_param():
    from fastapi.testclient import TestClient

    from peoplesearch.api import app as api

    seen = []

    class FakePipeline:
        async def search(self, q, k, target=None, backends=None, debug=False, verify=None, hints=None,
                         rerank=None, deadline_ms=None):
            seen.append(verify if rerank is None else (verify, rerank, deadline_ms))
            return {"query": q, "route": "", "plan": QueryPlan(query=q, target="person").model_dump(), "results": []}

    api.state.update(pipeline=FakePipeline(), settings=type("S", (), {"default_k": 5})())
    client = TestClient(api.app)  # no lifespan context: state is prepared above
    for query in ("", "&verify=true", "&verify=false", "&rerank=none&rerank_depth=5",
                  "&rerank=m&rerank_depth=10&rerank_chars=300&deadline_ms=5000"):
        assert client.get("/search?q=x" + query).status_code == 200
    assert seen == [None, True, False, False, (None, RerankOverrides("m", 10, None, 300), 5000)]


# ---------------------------------------------------------------- cards and reranker

def person_card(person, jobs, schools):
    return CONFIG.cards.by_entity["person"].render(person, {"job": jobs, "education": schools})


def company_card(company):
    return CONFIG.cards.by_entity["company"].render(company, {})


def test_person_card_lists_current_and_three_recent_past_jobs():
    jobs = [{"title": "CTO", "name": "Acme", "industry": "Software", "from_year": 2020, "_current": True}] + [
        {"title": f"Eng{y}", "name": "Co", "from_year": y, "to_year": y + 1, "_current": False} for y in range(2010, 2015)]
    card = person_card({"name": "Ada", "headline": "Builder", "total_months": 150}, jobs,
                       [{"name": "MIT", "degree": "BS"}, {"name": None, "degree": None}])
    assert "Current: CTO at Acme (Software) (2020-now)" in card
    assert card.count("Past:") == 3 and "Eng2014 at Co (2014-2015)" in card and "Eng2010" not in card
    assert "12 years of experience" in card and "Education: MIT (BS)" in card and len(card) <= 600


def test_company_card_and_length_cap():
    card = company_card({"name": "Acme", "industry": "Insurance", "categories": ["a", "b"], "employees": 120,
                         "founded_year": 1999})
    assert card == "Acme\nInsurance\nTags: a, b\nHeadcount: 120\nFounded 1999"
    assert len(company_card({"name": "x" * 2000})) == 600


def test_parse_scores_accepts_both_response_shapes():
    assert parse_scores({"results": [{"index": 1, "relevance_score": 0.2}, {"index": 0, "relevance_score": 0.9}]}, 2) == [0.9, 0.2]
    assert parse_scores({"data": [{"index": 0, "score": 0.5}]}, 1) == [0.5]
    with pytest.raises(ValueError):
        parse_scores({"results": []}, 1)


# ---------------------------------------------------------------- cost, cache, overrides


class CostScorer:
    def __init__(self, scores=None, cost=None):
        self.scores, self.cost, self.calls = scores or {}, cost, []

    async def score(self, query, documents):
        self.calls.append((query, documents))
        return Scored([self.scores.get(d, 0.0) for d in documents], self.cost)


class MemoryCache:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, key, value):
        self.data[key] = value


def test_verified_reports_docs_cost_and_fallback_reason():
    out = rerank(Verifier(CostScorer({"card b": 1.0}, cost=0.0001), weight=1.0), fused("a", "b"))
    assert [c.id for c in out.fused] == ["b", "a"] and out.docs == 2 and out.cost_usd == 0.0001 and out.fallback is None
    late = rerank(Verifier(FakeScorer(delay=0.5)), fused("a", "b"), 300)
    assert late.fallback == "timeout" and [c.id for c in late.fused] == ["a", "b"]


def test_max_chars_cuts_cards():
    scorer = CostScorer()
    rerank(Verifier(scorer, max_chars=4), fused("a"))
    assert scorer.calls == [("q", ["card"])]


def test_cached_scorer_only_sends_unseen_documents():
    inner = CostScorer({"x": 0.5, "y": 0.25, "z": 1.0}, cost=0.002)
    scorer = CachedScorer(inner, "m", MemoryCache())
    first = asyncio.run(scorer.score("q", ["x", "y"]))
    second = asyncio.run(scorer.score("q", ["y", "z"]))
    assert first.scores == [0.5, 0.25] and first.cached == 0 and first.cost_usd == 0.002
    assert second.scores == [0.25, 1.0] and second.cached == 1
    assert inner.calls == [("q", ["x", "y"]), ("q", ["z"])]
    third = asyncio.run(scorer.score("q", ["x", "z"]))
    assert third.cached == 2 and third.cost_usd == 0.0 and len(inner.calls) == 2


def test_card_renderer_adds_profile_text_only():
    from peoplesearch.core.interfaces import TextHit
    from peoplesearch.core.cards import RichCards

    class Graph:
        def cards(self, target, ids):
            return {i: f"facts {i}" for i in ids}

    class Text:
        def fetch(self, collection, ids):
            return [TextHit("p1", "p1:job", "a job", 0.0, {"kind": "position"}),
                    TextHit("p1", "p1:profile", "builds ML systems", 0.0, {"kind": "profile"})]

    assert RichCards(Graph(), Text(), CONFIG.schema.entities, CONFIG.cards)("person", ["p1", "p2"]) == {
        "p1": "facts p1\nAbout: builds ML systems", "p2": "facts p2"}


def test_overrides_pick_model_depth_and_chars_per_request():
    base_scorer, other = CostScorer(), CostScorer()
    pipeline = SearchPipeline.__new__(SearchPipeline)
    pipeline.verifier = Verifier(base_scorer, depth=30, weight=0.5, model="base")
    pipeline.scorer_for = {"other": other}.get
    assert pipeline._verifier_for(None) is pipeline.verifier
    v = pipeline._verifier_for(RerankOverrides("other", 10, 1.0, 300))
    assert (v.scorer, v.model, v.depth, v.weight, v.max_chars) == (other, "other", 10, 1.0, 300)
    same = pipeline._verifier_for(RerankOverrides(depth=20))
    assert (same.scorer, same.model, same.depth, same.weight) == (base_scorer, "base", 20, 0.5)
