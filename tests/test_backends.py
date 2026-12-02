"""Routing with some retrieval backends switched off (no databases needed)."""

import pytest

from peoplesearch.core.backends import Backends
from peoplesearch.core.plan import Constraint, Op, QueryPlan
from peoplesearch.core.routing import route
from peoplesearch.domain.people.catalog import CATALOG


def _plan() -> QueryPlan:
    return QueryPlan(query="q", target="person", constraints=[
        Constraint(field="employer", op=Op.IN, value=["Spotify"]),
        Constraint(field="employer_size", op=Op.RANGE, value=[50, 500]),
        Constraint(field="topic", op=Op.MATCH, value=["search"]),
        Constraint(field="similar_company", op=Op.SIMILAR, value={"name": "X"}),
    ])


def test_parse():
    assert Backends.parse(None) == Backends() == Backends.parse("all")
    b = Backends.parse("graph, Lexical")
    assert (b.vector, b.lexical, b.graph) == (False, True, True) and b.text_mode == "lexical"
    assert Backends.parse("vector").text_mode == "vector" and Backends.parse("graph").text_mode is None
    with pytest.raises(ValueError):
        Backends.parse("vectors")


def test_all_backends_is_unchanged_routing():
    ex = route(_plan(), CATALOG, Backends())
    assert ex.route == "expand→graph→text" and ex.text_query == "search"


def test_graph_off_turns_filters_into_text():
    ex = route(_plan(), CATALOG, Backends.parse("vector,lexical"))
    assert not ex.graph and not ex.expansions
    assert ex.text_query == "Spotify search X" and ex.route == "text"
    assert any("employer_size" in n for n in ex.notes)  # numeric range dropped, not searched as text


def test_text_off_keeps_only_graph():
    ex = route(_plan(), CATALOG, Backends.parse("graph"))
    assert [c.field for c in ex.graph] == ["employer", "employer_size"]
    assert ex.text_query is None and not ex.expansions and ex.route == "graph"


def test_single_text_mode_is_labelled():
    ex = route(QueryPlan(query="search ranking"), CATALOG, Backends.parse("lexical"))
    assert ex.text_query == "search ranking" and ex.route == "text(lexical)"


def test_nothing_servable_is_empty():
    ex = route(QueryPlan(query="search ranking"), CATALOG, Backends.parse("graph"))
    assert ex.route == "empty"
