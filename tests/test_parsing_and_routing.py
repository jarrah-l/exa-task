"""Unit tests that need no databases: fallback parser, prompt rendering, LLM-output validation, routing, fusion, Cypher compilation."""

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
from peoplesearch.domain.people.fallback_parser import FallbackParser


@pytest.fixture(scope="module")
def parser() -> FallbackParser:
    gaz = Gazetteer(
        companies={"google": [("1", 20)], "openai": [("2", 70)], "salesforce": [("3", 130)],
                   "harness": [("4", 1)], "yahoo": [("5", 3)], "new relic": [("6", 12)]},
        schools={"stanford": [("stanford university", 200)], "berkeley": [("uc berkeley", 300)]},
        places={"san francisco", "berlin", "seattle"},
        display={"1": "Google", "2": "OpenAI", "3": "Salesforce", "stanford university": "Stanford University"},
    )
    return FallbackParser(gaz)


def fields(plan: QueryPlan) -> dict[str, Constraint]:
    return {c.field: c for c in plan.constraints}


def test_fallback_spots_known_company_and_keeps_whole_query_as_text(parser):
    plan = parser.parse_sync("engineers who worked at openai")
    assert fields(plan)["employer"].resolved == ["2"]
    assert plan.text_query == "engineers who worked at openai" and plan.target == "person"


def test_fallback_spots_school_and_multiword_names(parser):
    f = fields(parser.parse_sync("new relic people who studied at stanford"))
    assert f["employer"].resolved == ["6"] and f["school"].resolved == ["stanford university"]


def test_fallback_ignores_rare_one_word_names(parser):
    # "harness" is a company in the gazetteer but a barely-known one, and here just a verb.
    assert not fields(parser.parse_sync("engineers who harness llms"))


def test_fallback_uses_company_field_for_company_target(parser):
    plan = parser.parse_sync("companies like google", target="company")
    assert plan.target == "company" and fields(plan)["company"].resolved == ["1"]
    assert "school" not in fields(parser.parse_sync("stanford", target="company"))


def test_fallback_on_empty_query(parser):
    plan = parser.parse_sync("   ")
    assert plan.constraints == [] and plan.text_query is None


def _domain() -> Domain:
    return Domain("t", CATALOG, ENTITIES, "person", graph=None, text=None, fallback_parser=None, resolver=None)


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
    plan = QueryPlan(query="q", target="person", constraints=[
        Constraint(field="employer", op=Op.IN, value=["Salesforce"], temporal=Temporal.CURRENT),
        Constraint(field="title", op=Op.MATCH, value=["sales leader"], temporal=Temporal.CURRENT),
    ])
    ex = route(plan, CATALOG)
    assert ex.route == "graph→text" and ex.text_query == "sales leader" and ex.text_temporal == "current"
    assert [c.field for c in ex.graph] == ["employer"]
    assert not ex.text_is_free  # only a parser-normalised concept: concept_text_mode may apply

    plan.text_query = "kubernetes"
    assert route(plan, CATALOG).text_is_free  # words the user typed keep keyword matching


def test_routing_labels():
    plan = QueryPlan(query="q", target="person", constraints=[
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


def test_closed_values_match_case_insensitively_and_unknown_are_dropped():
    from types import SimpleNamespace

    domain = SimpleNamespace(catalog=CATALOG, entities={"person": None}, default_target="person")
    raw = {"constraints": [
        {"field": "seniority", "op": "in", "value": ["director", "VP", "wizard"], "temporal": "current"},
        {"field": "function", "op": "in", "value": ["sales"], "temporal": "current"},
    ]}
    plan = validate_plan(raw, "q", domain, "person", parser="llm")
    seniority, function = plan.constraints
    assert seniority.value == ["Director"] and function.value == ["Sales"]
    assert any("VP" in n and "wizard" in n for n in plan.notes)


def test_closed_values_come_from_field_stats_when_present():
    from types import SimpleNamespace

    domain = SimpleNamespace(catalog=CATALOG, entities={"person": None}, default_target="person",
                             field_stats={"seniority": {"values": {"Director": 40, "Staff": 7}}})
    raw = {"constraints": [{"field": "seniority", "op": "in", "value": ["staff", "C-Level"]}]}
    plan = validate_plan(raw, "q", domain, "person", parser="llm")
    assert plan.constraints[0].value == ["Staff"]


def _prompt_domain(**kw) -> Domain:
    from peoplesearch.domain.people import PROMPT

    return Domain("t", CATALOG, ENTITIES, "person", graph=None, text=None, fallback_parser=None, resolver=None,
                  llm_guidance=PROMPT.guidance, llm_examples=PROMPT.examples, llm_kind_notes=PROMPT.kind_notes, **kw)


def test_prompt_lists_fields_per_target_with_per_kind_instructions():
    from peoplesearch.core.parsing import render_prompt

    prompt = render_prompt(_prompt_domain())
    for kind in ("entity", "closed", "tags", "text", "number", "place", "exemplar"):
        assert f"\n- {kind}: " in prompt
    person, company = prompt.index("Fields when target is person:"), prompt.index("Fields when target is company:")
    assert person < prompt.index("- employer_industry (tags") < company < prompt.index("- industry (tags")
    assert "spelling out abbreviations" in prompt and "soft ranges" in prompt
    assert len(prompt) < 9500 and prompt.count("\nQuery:") <= 5


def test_prompt_uses_field_stats_and_has_no_vocabulary_patches():
    from peoplesearch.core.parsing import render_prompt

    stats = {"seniority": {"values": {"Director": 40, "Manager": 25}},
             "headcount": {"min": 1, "max": 9e5, "p10": 3, "p50": 20, "p90": 900}}
    prompt = render_prompt(_prompt_domain(field_stats=stats))
    assert "Values: Director (40), Manager (25)" in prompt
    assert "p10 3, p50 20, p90 900" in prompt
    assert "Senior, Specialist" not in prompt  # catalog list replaced by the data's values
    for patch in ("evp", "c-suite", "sdr", "ROLE_TERMS"):
        assert patch not in prompt.lower()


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


def test_company_field_on_a_person_is_read_as_the_field_with_the_same_vocabulary():
    from peoplesearch.core.parsing import validate_plan

    raw = {"target": "person", "constraints": [
        {"field": "industry", "op": "match", "value": ["artificial intelligence"], "required": True},
        {"field": "headcount", "op": "range", "value": [100, None]}]}
    plan = validate_plan(raw, "devs at ai companies", _prompt_domain(), None, "llm")
    assert [c.field for c in plan.constraints] == ["employer_industry"]
    assert any("read it as 'employer_industry'" in n for n in plan.notes)
    assert any("unsupported field 'headcount'" in n for n in plan.notes)



def test_closed_values_rank_unless_marked_required():
    raw = {"target": "person", "constraints": [
        {"field": "function", "op": "in", "value": ["Engineering and Technical"]},
        {"field": "seniority", "op": "in", "value": ["Director"], "required": True, "negate": True},
        {"field": "school", "op": "in", "value": ["Stanford University"], "required": True}]}
    plan = validate_plan(raw, "technical founders from stanford", _prompt_domain(), None, "llm")
    required = {c.field: c.required for c in plan.constraints}
    assert required == {"function": False, "seniority": True, "school": True}


def test_fallback_plan_takes_the_target_nearest_the_query_when_the_llm_is_late():
    import numpy as np

    from peoplesearch.core.target import TargetChooser

    space = {"person: people": [1, 0], "company: firms": [0, 1], "consulting firms with 50-500 staff": [0.2, 1]}
    chooser = TargetChooser({"person": "people", "company": "firms"},
                            lambda texts: np.array([space[t] for t in texts], dtype=np.float32))
    assert chooser.choose("consulting firms with 50-500 staff") == "company"

    class Fast:
        name = "fallback"

        async def parse(self, q, target=None):
            return QueryPlan(query=q, target=target or "person")

    class Slow:
        name = "llm"

        async def parse(self, q, target=None):
            await asyncio.sleep(1)

    parser = SpeculativeParser(Fast(), Slow(), deadline_ms=10, choose_target=chooser.choose)
    plan = asyncio.run(parser.parse("consulting firms with 50-500 staff"))
    assert plan.target == "company" and any("missed" in n for n in plan.notes)
    assert asyncio.run(parser.parse("consulting firms with 50-500 staff", "person")).target == "person"


def test_speculative_pool_is_used_within_graph_candidates_only_when_it_covers_enough():
    from peoplesearch.core.executor import Executor

    pool = [TextHit("a", "a1", "", 1.0, {}), TextHit("b", "b1", "", 0.9, {}), TextHit("c", "c1", "", 0.8, {})]
    assert Executor._from_pool(pool, None, 2) is pool
    assert [h.entity_id for h in Executor._from_pool(pool, ["a", "c", "z"], 2)] == ["a", "c"]
    assert Executor._from_pool(pool, ["a", "z"], 2) is None  # too few left: search the candidates instead


def test_core_prompt_text_names_no_domain_words():
    """core/ is domain-agnostic: words of the people/company corpus may appear only in domain config."""
    from peoplesearch.core import parsing

    core_text = " ".join([*parsing.KIND_INSTRUCTIONS.values(), parsing.RULES]).lower()
    for word in ("compan", "person", "people", "employer", "school", "title", "seniority", "founder", "job", "role"):
        assert word not in core_text, word


def test_schema_file_loads_and_rejects_unknown_targets(tmp_path):
    from peoplesearch.core.schema_config import Schema
    from peoplesearch.domain.people.catalog import SCHEMA

    assert SCHEMA.default_target == "person" and SCHEMA.catalog.get("employer_industry").vocab == "company_tags"
    assert SCHEMA.catalog.get("similar_company").expansion.rewrite_to == {"person": "employer", "company": "company"}
    bad = tmp_path / "schema.toml"
    bad.write_text('[entities.item]\ndescription = "x"\ncollection = "c"\n'
                   '[[fields]]\nname = "f"\nbackend = "graph"\ndescription = "d"\nops = ["in"]\ntargets = ["nope"]\n')
    with pytest.raises(ValueError, match="unknown entity types"):
        Schema.load(bad)
