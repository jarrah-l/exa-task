"""Keeps a role search on the job the graph matched.

For "sales leaders at Salesforce" the graph finds current Salesforce employees, and the role is then
ranked semantically over their job chunks. Without this filter, someone who is a Salesforce engineer
today but was a sales director elsewhere would rank high. Job chunks carry their employer key, so
when the query names a hard employer for the same time frame, only that employer's jobs are searched.
"""

from __future__ import annotations

from typing import Sequence

from peoplesearch.core.plan import Constraint

from .catalog import PERSON


def _sql_list(values: Sequence[str]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def scoped_text_filter(target: str, text_temporal: str | None, graph: Sequence[Constraint]) -> str | None:
    if target != PERSON or text_temporal is None:
        return None
    for c in graph:
        if (c.field == "employer" and c.resolved and c.required and not c.negate
                and c.temporal.value == text_temporal):
            return f"company_key IN ({_sql_list(c.resolved)})"
    return None
