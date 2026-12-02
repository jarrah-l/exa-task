"""Nested ("where") plans for multi-hop queries: validation, execution order, and Cypher."""

import asyncio
import json
import re

from peoplesearch.core.domain import Domain
from peoplesearch.core.executor import Executor
from peoplesearch.core.interfaces import GraphHit
from peoplesearch.core.parsing import MAX_NESTING, render_prompt, validate_plan
from peoplesearch.core.pipeline import SearchPipeline
from peoplesearch.core.plan import Constraint, Op, QueryPlan, Temporal
from people_domain import (CATALOG, COMPANY, ENTITIES, GRAPH, PERSON, PROMPT, compile_company_query,
                           compile_person_query, gazetteer, make_resolver)

GAZ = gazetteer(companies={"apple": [("9", 50)]}, schools={"mit": [("mit", 5)]})


def _domain(graph=None) -> Domain:
    return Domain("t", CATALOG, ENTITIES, PERSON, graph=graph, text=None,
                  resolver=make_resolver(GAZ), llm_guidance=PROMPT.guidance, llm_examples=PROMPT.examples,
                  llm_kind_notes=PROMPT.kind_notes)


# "C-level executives at companies founded by ex-Apple employees"
RAW = {"target": "person", "constraints": [
    {"field": "seniority", "op": "in", "value": ["C-Level"], "temporal": "current", "required": True},
    {"field": "employer", "op": "where", "temporal": "current", "value": {"constraints": [
        {"field": "employee", "op": "where", "temporal": "any", "value": {"constraints": [
            {"field": "seniority", "op": "in", "value": ["Founder"], "required": True},
            {"field": "employer", "op": "in", "value": ["Apple"], "temporal": "former"},
        ]}},
    ]}},
]}


def test_validation_nests_plans_over_the_linked_type():
    plan = validate_plan(RAW, "q", _domain(), None, "llm")
    outer = plan.constraints[1]
    assert outer.op is Op.WHERE and outer.where.target == COMPANY
    inner = outer.where.constraints[0]
    assert inner.field == "employee" and inner.where.target == PERSON
    assert [c.field for c in inner.where.constraints] == ["seniority", "employer"]
    assert inner.where.constraints[1].temporal is Temporal.FORMER


def test_validation_rejects_where_on_unlinked_fields_and_too_deep_plans():
    raw = {"constraints": [{"field": "location", "op": "where", "value": {"constraints": []}}]}
    plan = validate_plan(raw, "q", _domain(), "person", "llm")
    assert all(c.op is not Op.WHERE for c in plan.constraints)
    deep = {"constraints": [{"field": "seniority", "op": "in", "value": ["C-Level"]}]}
    for _ in range(MAX_NESTING + 1):
        deep = {"constraints": [{"field": "employer", "op": "where", "value": {"constraints": [
            {"field": "employee", "op": "where", "value": deep}]}}]}
    plan = validate_plan(deep, "q", _domain(), "person", "llm")
    assert any("nested deeper" in n for n in plan.notes)


def test_prompt_offers_where_on_linking_fields_only():
    prompt = render_prompt(_domain())
    assert "- employer (entity; in/where; temporal)" in prompt and "- employee (entity; where; temporal)" in prompt
    assert "- school (entity; in)" in prompt


class RecordingGraph:
    """Answers each graph query by target and records the constraints it was given."""

    def __init__(self):
        self.calls = []

    def find(self, target, constraints, limit):
        self.calls.append((target, constraints))
        return [GraphHit({"person": "p1", "company": "c1"}[target])]


def test_pipeline_runs_nested_plans_innermost_first():
    graph = RecordingGraph()
    domain = _domain(graph)
    plan = validate_plan(RAW, "q", domain, None, "llm")
    pipeline = SearchPipeline(domain, parser=None, executor=Executor(domain))
    from peoplesearch.core.backends import Backends

    resolved = asyncio.run(pipeline._resolve(plan, Backends()))
    assert [t for t, _ in graph.calls] == ["person", "company"]  # founders first, then their companies
    founders = graph.calls[0][1]
    assert next(c for c in founders if c.field == "employer").resolved == ["9"]  # names still resolved
    assert graph.calls[1][1][0].resolved == ["p1"]
    assert resolved.constraints[1].resolved == ["c1"]


def test_employee_link_binds_unanchored_job_facts_to_the_same_job():
    founders = QueryPlan(query="q", target=PERSON, constraints=[
        Constraint(field="seniority", op=Op.IN, value=["Founder"], temporal=Temporal.CURRENT),
        Constraint(field="employer", op=Op.IN, value=["Apple"], resolved=["9"], temporal=Temporal.FORMER),
        Constraint(field="function", op=Op.IN, value=["Product"], resolved=None, temporal=Temporal.FORMER),
    ])
    link = Constraint(field="employee", op=Op.WHERE, value=[], where=founders, resolved=["p1", "p2"])
    cypher, params = compile_company_query([link], 10)
    assert re.search(r"\((?:n|n_\d+:Company)\)<-\[(r_\d+):WORKED_AT\]-\(o_\d+:Person\)", cypher)
    assert ".seniority IN" in cypher and ["Founder"] in params.values()
    # The Apple job's own facts stay with that job (checked when the nested plan ran), not this one.
    assert ".function" not in cypher and ["Product"] not in params.values()
    assert ["p1", "p2"] in params.values()


def test_person_employer_filters_on_nested_company_ids():
    sub = QueryPlan(query="q", target=COMPANY, constraints=[Constraint(field="headcount", op=Op.RANGE, value=[1, 9])])
    c = Constraint(field="employer", op=Op.WHERE, value=[], where=sub, resolved=["c1", "c2"], temporal=Temporal.CURRENT)
    cypher, params, _ = compile_person_query([c], 10)
    assert ".key IN" in cypher and ["c1", "c2"] in params.values()


def test_role_at_the_linking_company_is_checked_on_the_link_not_the_nested_query():
    # "companies founded by ex-Apple people": Founder (any time) is the job here, Apple is a former job.
    founders = QueryPlan(query="q", target=PERSON, constraints=[
        Constraint(field="seniority", op=Op.IN, value=["Founder"]),
        Constraint(field="employer", op=Op.IN, value=["Apple"], resolved=["9"], temporal=Temporal.FORMER),
    ])
    link = Constraint(field="employee", op=Op.WHERE, value=[], where=founders)
    graph = RecordingGraph()
    graph.bound_on_link = GRAPH.bound_on_link
    domain = _domain(graph)
    pipeline = SearchPipeline(domain, parser=None, executor=Executor(domain))
    from peoplesearch.core.backends import Backends

    plan = QueryPlan(query="q", target=COMPANY, constraints=[link])
    asyncio.run(pipeline._resolve(plan, Backends()))
    assert [c.field for c in graph.calls[0][1]] == ["employer"]  # Founder left out of the nested query
    cypher, params = compile_company_query(plan.constraints, 10)
    assert ".seniority IN" in cypher and ["Founder"] in params.values() and ["p1"] in params.values()


def test_structural_nested_plans_compile_into_one_statement():
    # "C-level executives at companies founded by ex-Apple people", nothing executed beforehand.
    plan = validate_plan(RAW, "q", _domain(), None, "llm")
    employer = plan.constraints[1]
    employer.where.constraints[0].where.constraints[1].resolved = ["9"]
    assert GRAPH.inlines(employer)
    cypher, params, _ = compile_person_query(plan.constraints, 10)
    assert ["9"] in params.values() and ["Founder"] in params.values()
    # One prelude: from Apple, one hop back to its former staff, one more to the companies they founded.
    assert cypher.count("CALL (") == 1 and "WHERE EXISTS" not in cypher
    assert re.search(r"\(n_\d+:Company\)<-\[r_\d+:WORKED_AT\]-\(o_\d+:Person\)-\[r_\d+:WORKED_AT\]->\(o_\d+:Company\)", cypher)
    variables = re.findall(r"\b([a-z]+_\d+)\b", cypher)
    assert variables and len(set(variables)) == len(set(variables))  # fresh names per subquery


def test_nested_plans_become_preludes_that_anchor_the_outer_match():
    # The founders also went to MIT: two facts about different records, so the founders get a prelude.
    raw = json.loads(json.dumps(RAW))
    raw["constraints"][1]["value"]["constraints"][0]["value"]["constraints"].append(
        {"field": "school", "op": "in", "value": ["MIT"]})
    plan = validate_plan(raw, "q", _domain(), None, "llm")
    plan.constraints[1].where.constraints[0].where.constraints[1].resolved = ["9"]
    cypher, _, _ = compile_person_query(plan.constraints, 10)
    lines = cypher.splitlines()
    assert lines[0].startswith("CALL () {") and lines[1].startswith("CALL (k_")  # innermost first
    assert re.search(r"o0\.key IN k_\d+", cypher)  # the outer MATCH starts from the collected keys
    assert all(re.search(r"WITH n, k_\d+, k_\d+", x) for x in lines if x.startswith("WITH n"))




def test_nested_plans_with_any_text_fact_are_executed_not_inlined():
    sub = QueryPlan(query="q", target=PERSON, constraints=[
        Constraint(field="employer", op=Op.IN, value=["Google"], resolved=["9"], temporal=Temporal.FORMER),
        Constraint(field="title", op=Op.MATCH, value=["engineer"], required=False),
    ])
    assert not GRAPH.inlines(Constraint(field="employee", op=Op.WHERE, value=[], where=sub))


def test_nested_results_carry_the_chain_and_rank_by_link_count():
    plan = validate_plan(RAW, "q", _domain(), None, "llm")
    plan.constraints[1].where.constraints[0].where.constraints[1].resolved = ["9"]
    cypher, _, _ = compile_person_query(plan.constraints, 10)
    assert "via: head([e IN kv_" in cypher and "links DESC" in cypher and "<- " in cypher
    company = validate_plan(RAW["constraints"][1]["value"] | {"target": "company"}, "q", _domain(), "company", "llm")
    company.constraints[0].where.constraints[1].resolved = ["9"]
    cypher, _ = compile_company_query(company.constraints, 10)
    assert "AS chain" in cypher and "links DESC" in cypher


def test_linking_company_is_not_the_nested_plans_own_employer():
    # "companies founded by ex-Apple people": Apple must not qualify through its own staff.
    ex_apple = QueryPlan(query="q", target=PERSON, constraints=[
        Constraint(field="employer", op=Op.IN, value=["Apple"], resolved=["9"], temporal=Temporal.FORMER)])
    link = Constraint(field="employee", op=Op.WHERE, value=[], where=ex_apple)
    cypher, params = compile_company_query([link], 10)
    keys = [k for k, v in params.items() if v == ["9"]]
    assert any(re.search(rf"NOT \w+\.key IN \${k}\b", cypher) for k in keys)


def test_named_staff_facts_start_from_the_named_entities():
    # "companies employing Berkeley alumni who used to work at Airbnb": one prelude per named fact,
    # each walking out from the school or company rather than checking every company's staff.
    cons = [Constraint(field="staff_school", op=Op.IN, value=["Berkeley"], resolved=["berkeley"]),
            Constraint(field="staff_past_employer", op=Op.IN, value=["Airbnb"], resolved=["9"])]
    cypher, _ = compile_company_query(cons, 10)
    assert cypher.count("CALL (") == 2 and "WHERE EXISTS" not in cypher
    assert re.search(r"n\.key IN k_\d+ AND n\.key IN k_\d+", cypher)


def test_warmup_replays_cached_plans_through_the_graph_and_skips_bad_ones():
    from peoplesearch.core.warmup import warm_graph

    graph = RecordingGraph()
    graph.inlines = lambda c: False
    blobs = [json.dumps(RAW).encode(), b"not json", json.dumps({"target": "person", "constraints": []}).encode()]
    assert warm_graph(_domain(graph), blobs, 10) == 1
    (target, constraints), = graph.calls
    assert target == PERSON
    nested = next(c for c in constraints if c.where is not None)
    assert nested.resolved == []  # executed separately at search time, so it arrives as ids
