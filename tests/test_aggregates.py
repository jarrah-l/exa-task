"""Counted ("the most", "how many", "top N") relationship constraints: parsing, validation, ranking, Cypher."""

from peoplesearch.core.domain import Domain
from peoplesearch.core.interfaces import GraphHit, TextHit
from peoplesearch.core.parsing import render_prompt, validate_plan
from peoplesearch.core.plan import Aggregate, Constraint, Op
from peoplesearch.core.ranking import fuse
from peoplesearch.domain.people.catalog import CATALOG, ENTITIES
from peoplesearch.domain.people.gazetteer import Gazetteer
from peoplesearch.domain.people.graph import compile_company_query
from peoplesearch.domain.people import PROMPT


def _domain() -> Domain:
    return Domain("t", CATALOG, ENTITIES, "person", graph=None, text=None, fallback_parser=None, resolver=None,
                  llm_guidance=PROMPT.guidance, llm_examples=PROMPT.examples, llm_kind_notes=PROMPT.kind_notes)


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
    assert '"aggregate"' in prompt and "Countable." in prompt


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


def test_with_text_the_text_query_decides_who_qualifies_and_count_orders():
    graph = [GraphHit("writer", count=4), GraphHit("eng1", count=3), GraphHit("eng2", count=2)]
    text = [TextHit("eng2", "e2", "", 1.0), TextHit("eng1", "e1", "", 0.9)]
    assert [f.id for f in fuse(graph, text)] == ["eng1", "eng2"]
