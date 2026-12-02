"""Synonym groups supplied as data expand constraint values before resolution."""

import json

from peoplesearch.core.plan import Constraint, Op, QueryPlan
from peoplesearch.core.synonyms import Synonyms


def _plan(*constraints):
    return QueryPlan(query="q", target="person", constraints=list(constraints), parser="test")


def test_missing_file_means_no_synonyms(tmp_path):
    syn = Synonyms.load(tmp_path / "absent.json")
    plan = syn.expand(_plan(Constraint(field="employer", op=Op.IN, value=["Meta"])))
    assert len(syn) == 0 and plan.constraints[0].value == ["Meta"]


def test_groups_expand_values_case_insensitively_and_respect_fields(tmp_path):
    path = tmp_path / "synonyms.json"
    path.write_text(json.dumps([["Facebook", "Meta"], {"fields": ["school"], "same": ["UC Berkeley", "Cal"]}]))
    syn = Synonyms.load(path)
    plan = syn.expand(_plan(
        Constraint(field="employer", op=Op.IN, value=["meta"]),
        Constraint(field="employer", op=Op.IN, value=["Cal"]),  # the school group doesn't apply here
        Constraint(field="school", op=Op.IN, value=["cal"]),
        Constraint(field="employer_size", op=Op.RANGE, value=[10, None]),
    ))
    employer, other, school, size = plan.constraints
    assert employer.value == ["meta", "Facebook"]
    assert other.value == ["Cal"]
    assert school.value == ["cal", "UC Berkeley"]
    assert size.value == [10, None]
    assert any("Facebook" in n for n in plan.notes)


def test_prompt_asks_for_alternate_names():
    from peoplesearch.core.catalog import FieldKind
    from peoplesearch.core.parsing import KIND_INSTRUCTIONS
    from peoplesearch.domain.people import PROMPT

    assert "alternate names" in KIND_INSTRUCTIONS[FieldKind.ENTITY]
    assert "Facebook" in PROMPT.kind_notes["entity"]  # the domain's own example, kept out of core
