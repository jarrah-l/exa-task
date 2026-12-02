"""The graph is driven by the domain's config: no domain code, shorthand fields, cards, name rules."""

from pathlib import Path

from peoplesearch.core.cards import render
from peoplesearch.core.plan import Constraint, Op, QueryPlan, Temporal
from people_domain import CONFIG, GRAPH, compile_company_query

DOMAIN_DIR = Path(__file__).parents[1] / "src/peoplesearch/domain"


def test_domains_are_data_files_only():
    code = [p for p in DOMAIN_DIR.rglob("*.py") if p.name != "__init__.py" or p.parent != DOMAIN_DIR]
    assert code == []


def test_every_graph_field_has_a_mapping():
    for spec in CONFIG.schema.catalog:
        if spec.backend.value == "graph":
            assert CONFIG.schema.graph.get(spec.name) is not None, spec.name


def test_shorthand_field_compiles_as_its_nested_plan():
    short = Constraint(field="staff_past_employer", op=Op.IN, value=["Uber"], resolved=["7"])
    nested = Constraint(field="employee", op=Op.WHERE, value=[], temporal=Temporal.CURRENT, where=QueryPlan(
        query="", target="person", constraints=[
            Constraint(field="employer", op=Op.IN, value=["Uber"], resolved=["7"], temporal=Temporal.FORMER)]))
    assert compile_company_query([short], 10) == compile_company_query([nested], 10)


def test_founder_role_is_checked_on_the_job_at_the_company():
    cypher, params = compile_company_query(
        [Constraint(field="founder_school", op=Op.IN, value=["MIT"], resolved=["mit"])], 10)
    assert ["Founder"] in params.values() and ["mit"] in params.values()
    link = cypher.split("<-[")[1].split(":")[0]
    assert f"{link}.seniority IN" in cypher and f"{link}.is_current" in cypher


def test_resolver_finds_the_node_type_behind_shorthands():
    from people_domain import gazetteer, make_resolver

    r = make_resolver(gazetteer(companies={"uber": [("7", 3)]}, schools={"mit": [("mit", 5)]}))
    plan = r.resolve(QueryPlan(query="q", target="company", constraints=[
        Constraint(field="staff_past_employer", op=Op.IN, value=["Uber, Inc."]),
        Constraint(field="founder_school", op=Op.IN, value=["MIT"])]))
    assert [c.resolved for c in plan.constraints] == [["7"], ["mit"]]


def test_card_templates():
    assert render("{a|b|?} [({c})]x", {"b": 2}) == "2 x"
    assert render("{a} years", {}) == ""
    assert render("{m/12:.0f}y {tags#2}", {"m": 30, "tags": ["x", "y", "z"]}) == "2y x, y"


def test_school_short_forms():
    rules = CONFIG.names.normalizer("school")
    assert {"berkeley", "university of california berkeley"} <= rules.aliases("University of California, Berkeley")
    assert "mit" in rules.aliases("Massachusetts Institute of Technology")
    assert CONFIG.names.normalizer("company").normalize("ServiceNow, Inc. (acquired)") == "servicenow"
    assert GRAPH.compiler.node("school").name_match == ("key",)
