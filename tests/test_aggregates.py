"""Counted ("the most", "how many", "top N") relationship constraints: parsing, validation, ranking, Cypher."""

from peoplesearch.core.domain import Domain
from peoplesearch.core.interfaces import GraphHit, TextHit
from peoplesearch.core.parsing import render_prompt, validate_plan
from peoplesearch.core.plan import Aggregate, Constraint, Op
from peoplesearch.core.ranking import fuse
from peoplesearch.domain.people.catalog import CATALOG, ENTITIES
from peoplesearch.domain.people.gazetteer import Gazetteer
from peoplesearch.domain.people.graph import compile_company_query
from peoplesearch.domain.people.prompts import EXAMPLES, GUIDANCE
from peoplesearch.domain.people.rule_parser import RuleParser

PARSER = RuleParser(Gazetteer(companies={"google": [("1", 20)], "meta": [("7", 50)], "hired": [("9", 1)]}, schools={}, places=set(),
                              display={"1": "Google", "7": "Meta"}))


def _domain() -> Domain:
    return Domain("t", CATALOG, ENTITIES, "person", graph=None, text=None, rule_parser=None, resolver=None,
                  llm_guidance=GUIDANCE, llm_examples=EXAMPLES)


def test_rules_parse_most_hires_as_a_counted_staff_constraint():
    plan = PARSER.parse_sync("companies that hire the most from meta")
    [c] = plan.constraints
    assert plan.target == "company" and c.field == "staff_past_employer" and c.resolved == ["7"]
    assert c.aggregate is Aggregate.COUNT and c.required
    assert plan.text_query is None and plan.limit is None


def test_rules_parse_top_n():
    plan = PARSER.parse_sync("top 5 companies hiring from google")
    assert plan.constraints[0].aggregate is Aggregate.COUNT and plan.limit == 5


def test_no_count_without_a_superlative():
    plan = PARSER.parse_sync("companies that hired people from google")
    [c] = plan.constraints  # "hired" is a company name in the data, but here it is the verb
    assert c.field == "staff_past_employer" and c.resolved == ["1"] and c.aggregate is None


def test_validation_keeps_aggregates_only_on_countable_fields():
    raw = {"target": "company", "limit": "3", "constraints": [
        {"field": "industry", "op": "match", "value": ["fintech"], "aggregate": "count"},
        {"field": "staff_past_employer", "op": "in", "value": ["Meta"], "required": False, "aggregate": "count"},
        {"field": "staff_school", "op": "in", "value": ["MIT"], "aggregate": "count"},
    ]}
    plan = validate_plan(raw, "q", _domain(), None, "llm")
    agg = {c.field: c.aggregate for c in plan.constraints}
    assert agg == {"industry": None, "staff_past_employer": Aggregate.COUNT, "staff_school": None}
    assert plan.constraints[1].required  # counting implies at least one
    assert plan.limit == 3 and len(plan.notes) == 2


def test_prompt_explains_aggregates():
    prompt = render_prompt(_domain())
    assert '"aggregate"' in prompt and "Countable (scope staff)" in prompt


def test_counted_company_cypher_aggregates_people():
    cs = [Constraint(field="staff_past_employer", op=Op.IN, value=["Meta"], resolved=["7"], aggregate=Aggregate.COUNT),
          Constraint(field="industry", op=Op.MATCH, value=["ai"])]
    cypher, params = compile_company_query(cs, 10)
    assert "count(DISTINCT m_) AS n" in cypher and "ORDER BY n DESC" in cypher
    assert "EXISTS" not in cypher  # the counted constraint is matched, not merely tested
    assert ["7"] in params.values()


def test_count_leads_ranking_and_text_breaks_ties():
    graph = [GraphHit("a", count=14), GraphHit("b", count=3), GraphHit("c", count=3)]
    ranked = fuse(graph, None)
    assert [f.id for f in ranked] == ["a", "b", "c"]
    assert ranked[0].breakdown["count"] == 14 and abs(sum(ranked[0].breakdown.values()) - ranked[0].score) < 1e-9


def test_countability_comes_from_the_schema():
    # Any field on a related record (one with a scope) can be counted; fields on the entity itself can't.
    assert CATALOG.get("employer").countable and CATALOG.get("staff_school").countable
    assert not CATALOG.get("location").countable and not CATALOG.get("headcount").countable


def test_counted_person_cypher_counts_distinct_employers():
    from peoplesearch.domain.people.graph import compile_person_query
    cs = [Constraint(field="employer", op=Op.IN, value=["Google", "Meta"], resolved=["1", "7"],
                     aggregate=Aggregate.COUNT),
          Constraint(field="location", op=Op.MATCH, value=["san francisco"])]
    cypher, _, _ = compile_person_query(cs, 10)
    assert "count(DISTINCT c0.name) AS n" in cypher and "ORDER BY n DESC" in cypher


def test_rules_leave_most_in_person_queries_alone():
    plan = PARSER.parse_sync("most senior engineers at google")
    assert all(c.aggregate is None for c in plan.constraints)


def test_with_text_the_text_query_decides_who_qualifies_and_count_orders():
    graph = [GraphHit("writer", count=4), GraphHit("eng1", count=3), GraphHit("eng2", count=2)]
    text = [TextHit("eng2", "e2", "", 1.0), TextHit("eng1", "e1", "", 0.9)]
    assert [f.id for f in fuse(graph, text)] == ["eng1", "eng2"]
