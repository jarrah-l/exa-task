"""Unit tests that need no databases: rule parser, LLM-output validation, routing, fusion, Cypher compilation."""

import asyncio

import pytest

from peoplesearch.core.domain import Domain
from peoplesearch.core.interfaces import GraphHit, TextHit
from peoplesearch.core.parsing import SpeculativeParser, validate_plan
from peoplesearch.core.plan import Constraint, Op, QueryPlan, Temporal
from peoplesearch.core.ranking import fuse
from peoplesearch.core.routing import route
from peoplesearch.domain.people.catalog import CATALOG, ENTITIES
from peoplesearch.domain.people.gazetteer import Gazetteer
from peoplesearch.domain.people.graph import compile_person_query
from peoplesearch.domain.people.rule_parser import RuleParser


@pytest.fixture(scope="module")
def parser() -> RuleParser:
    gaz = Gazetteer(
        companies={"google": [("1", 20)], "openai": [("2", 70)], "salesforce": [("3", 130)],
                   "harness": [("4", 1)], "yahoo": [("5", 3)], "yandex": [("6", 1)]},
        schools={"stanford": [("stanford university", 200)], "berkeley": [("uc berkeley", 300)]},
        places={"san francisco", "berlin", "seattle"},
        display={"1": "Google", "2": "OpenAI", "3": "Salesforce", "stanford university": "Stanford University"},
    )
    return RuleParser(gaz)


def fields(plan: QueryPlan) -> dict[str, Constraint]:
    return {c.field: c for c in plan.constraints}


def test_employer_current(parser):
    f = fields(parser.parse_sync("people that work at google"))
    assert f["employer"].resolved == ["1"] and f["employer"].temporal is Temporal.CURRENT


def test_former_employer_and_no_junk_text(parser):
    plan = parser.parse_sync("people who worked at openai and have since left")
    assert fields(plan)["employer"].temporal is Temporal.FORMER
    assert plan.text_query is None


def test_company_names_need_a_cue(parser):
    # "harness" is a company in the gazetteer but here it is just a verb.
    plan = parser.parse_sync("engineers who harness llms")
    assert "employer" not in fields(plan)


def test_employer_list_chain(parser):
    f = fields(parser.parse_sync("google or yandex or yahoo engineers based in zurich"))
    assert set(f["employer"].resolved) == {"1", "5", "6"}
    assert f["location"].value == ["zurich"]  # unknown place after "based in" is still a location
    assert "title" in f


def test_roles_and_soft_seniority(parser):
    plan = parser.parse_sync("senior backend engineers in Berlin")
    f = fields(plan)
    assert f["location"].value == ["berlin"]
    assert "engineer" in f["title"].value
    assert f["seniority"].required is False  # "senior" ranks, does not filter
    assert "backend" in plan.text_query


def test_function_and_leaders(parser):
    f = fields(parser.parse_sync("sales leaders at salesforce"))
    assert f["function"].value == ["Sales"] and "Director" in f["seniority"].value


def test_school_needs_education_cue(parser):
    assert "school" in fields(parser.parse_sync("engineers with a masters degree from stanford"))


def test_company_target(parser):
    plan = parser.parse_sync("email marketing companies similar to reply.io")
    assert plan.target == "company"
    sim = fields(plan)["similar_company"]
    assert sim.required is False  # boosts company search rather than filtering it
    assert parser.parse_sync("head of ai at companies similar to pitchbook").target == "person"


def _domain() -> Domain:
    return Domain("t", CATALOG, ENTITIES, "person", graph=None, text=None, rule_parser=None, resolver=None)


def test_validate_plan_drops_invalid_llm_output():
    raw = {"target": "person", "constraints": [
        {"field": "employer", "op": "in", "value": "Google", "temporal": "current"},
        {"field": "made_up", "op": "in", "value": ["x"]},
        {"field": "employer_size", "op": "range", "value": {"min": 50, "max": 500}},
    ], "text_query": "search"}
    plan = validate_plan(raw, "q", _domain(), None, "llm")
    f = fields(plan)
    assert f["employer"].value == ["Google"] and f["employer_size"].value == [50.0, 500.0]
    assert "made_up" not in f and plan.notes


def test_role_routes_to_text_scoped_to_its_temporal():
    plan = QueryPlan(query="q", constraints=[
        Constraint(field="employer", op=Op.IN, value=["Salesforce"], temporal=Temporal.CURRENT),
        Constraint(field="title", op=Op.MATCH, value=["sales leader"], temporal=Temporal.CURRENT),
    ])
    ex = route(plan, CATALOG)
    assert ex.route == "graph→text" and ex.text_query == "sales leader" and ex.text_temporal == "current"
    assert [c.field for c in ex.graph] == ["employer"]


def test_routing_labels():
    plan = QueryPlan(query="q", constraints=[
        Constraint(field="employer", op=Op.IN, value=["Spotify"]),
        Constraint(field="topic", op=Op.MATCH, value=["search"]),
        Constraint(field="similar_company", op=Op.SIMILAR, value={"name": "X"}),
    ])
    ex = route(plan, CATALOG)
    assert ex.route == "expand→graph→text" and ex.text_query == "search"


def test_fusion_graph_filters_text_reorders():
    graph = [GraphHit("a"), GraphHit("b"), GraphHit("c")]
    text = [TextHit("c", "c1", "", 1.0), TextHit("x", "x1", "", 0.9)]  # x is not a graph candidate
    ranked = [f.id for f in fuse(graph, text)]
    assert ranked[0] == "c" and "x" not in ranked


def test_cypher_same_job_and_former():
    cs = [Constraint(field="employer", op=Op.IN, value=["OpenAI"], resolved=["2"], temporal=Temporal.FORMER),
          Constraint(field="seniority", op=Op.IN, value=["Director"], temporal=Temporal.ANY)]
    cypher, params, groups = compile_person_query(cs, 10)
    assert len(groups) == 1  # seniority joins the employer's job rather than any job
    assert "NOT EXISTS" in cypher and ["2"] in params.values()


def test_speculative_parser_falls_back_on_deadline():
    class Slow:
        name = "slow"

        async def parse(self, q, target=None):
            await asyncio.sleep(1)
            return QueryPlan(query=q, parser="slow")

    class Fast:
        name = "fast"

        async def parse(self, q, target=None):
            return QueryPlan(query=q, parser="fast")

    plan = asyncio.run(SpeculativeParser(Fast(), Slow(), deadline_ms=50).parse("q"))
    assert plan.parser == "fast" and plan.notes


def test_company_described_by_its_staff(parser):
    plan = parser.parse_sync("companies with ex-google people on staff")
    assert plan.target == "company"
    assert fields(plan)["staff_past_employer"].resolved == ["1"]


def test_company_founded_by_alumni(parser):
    plan = parser.parse_sync("startups founded by stanford graduates")
    assert plan.target == "company"
    assert fields(plan)["founder_school"].resolved == ["stanford university"]

def test_llm_plan_values_are_mapped_onto_closed_vocabularies():
    from types import SimpleNamespace

    from peoplesearch.core.parsing import validate_plan
    from peoplesearch.domain.people.catalog import CATALOG

    domain = SimpleNamespace(catalog=CATALOG, entities={"person": None}, default_target="person")

    raw = {"constraints": [
        {"field": "seniority", "op": "in", "value": ["Director", "VP", "chief", "wizard"], "temporal": "current"},
        {"field": "function", "op": "in", "value": ["sales"], "temporal": "current"},
    ]}
    plan = validate_plan(raw, "q", domain, "person", parser="llm")
    seniority, function = plan.constraints
    assert seniority.value == ["Director", "President/Vice President", "Vice President", "C-Level"]
    assert function.value == ["Sales"]
    assert any("wizard" in n for n in plan.notes)


def test_role_search_stays_on_the_matched_employer():
    from peoplesearch.domain.people.text_filters import scoped_text_filter

    at_x = Constraint(field="employer", op=Op.IN, value=["X"], resolved=["1", "n:x"], temporal=Temporal.CURRENT)
    assert scoped_text_filter("person", "current", [at_x]) == "company_key IN ('1', 'n:x')"
    assert scoped_text_filter("person", "former", [at_x]) is None  # different job
    assert scoped_text_filter("person", None, [at_x]) is None


def test_strict_filter_on_sparse_field_is_explained():
    from types import SimpleNamespace

    from peoplesearch.core.pipeline import SearchPipeline

    domain = SimpleNamespace(field_coverage={("company", "revenue"): 0.59, ("company", "headcount"): 1.0})
    pipeline = SearchPipeline(domain, parser=None, executor=None)
    plan = QueryPlan(query="q", target="company", constraints=[
        Constraint(field="revenue", op=Op.RANGE, value=[1e7, None]),
        Constraint(field="headcount", op=Op.RANGE, value=[50, None]),
    ])
    assert pipeline._coverage_notes(plan) == [
        "revenue is known for 59% of company records; those without a value were excluded."]


def test_query_embeddings_persist_across_instances(tmp_path):
    from peoplesearch.infra.disk_cache import DiskCache
    from peoplesearch.infra.embedders import OpenAIEmbedder

    calls = []

    class Fake(OpenAIEmbedder):
        def __init__(self, disk):
            import threading
            from collections import OrderedDict
            from concurrent.futures import ThreadPoolExecutor
            self.model, self._disk = "m", disk
            self._queries, self._lock, self._pool = OrderedDict(), threading.Lock(), ThreadPoolExecutor(1)

        def _create(self, texts):
            calls.append(texts)
            return [[3.0, 4.0]]

    path = tmp_path / "c.sqlite"
    first = Fake(DiskCache(path, "q")).embed_query("Sales  Leaders")
    second = Fake(DiskCache(path, "q")).embed_query("sales leaders")  # a fresh process, in effect
    assert len(calls) == 1 and first.tolist() == second.tolist() == [0.6000000238418579, 0.800000011920929]


def test_llm_replies_persist_across_instances(tmp_path):
    import asyncio
    from types import SimpleNamespace

    from peoplesearch.core.parsing import LLMParser
    from peoplesearch.domain.people.catalog import CATALOG
    from peoplesearch.infra.disk_cache import DiskCache

    calls = []

    class Completions:
        async def create(self, **kw):
            calls.append(kw)
            msg = SimpleNamespace(content='{"target": "person", "constraints": [], "text_query": "x"}')
            return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    domain = SimpleNamespace(catalog=CATALOG, entities={"person": SimpleNamespace(name="person", description="p")},
                             default_target="person", llm_guidance="", llm_examples=[])
    path = tmp_path / "c.sqlite"
    for _ in range(2):  # two "server processes"
        plan = asyncio.run(LLMParser(domain, client, "m", disk_cache=DiskCache(path, "p")).parse("q"))
    assert len(calls) == 1 and plan.text_query == "x"


def test_short_industry_terms_match_whole_words_only():
    # 'ai' used to match 'retail', 'training' and 'email' categories, so banks and lenders passed an AI filter.
    from peoplesearch.domain.people.graph import _needles
    needles = _needles(["AI", "artificial intelligence", "bank"])
    matches = lambda text: any(n in f" {text} " for n in needles)
    assert matches("agentic ai") and matches("artificial intelligence ai") and matches("banking")
    assert not matches("retail") and not matches("airlines and aviation") and not matches("email marketing")


def test_years_experience_is_compiled_in_months():
    cs = [Constraint(field="years_experience", op=Op.RANGE, value=[5, None], required=False)]
    cypher, params, _ = compile_person_query(cs, 10)
    assert "total_months" in cypher and 60 in params.values()
