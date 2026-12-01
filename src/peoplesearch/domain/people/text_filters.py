"""Restricts role searches to the job they are about.

"sales leaders at Salesforce" should rank people by their *current Salesforce* job, not by a sales job
they held elsewhere ten years ago. Person text is chunked per job (plus one profile chunk), and each
job chunk carries its employer key and whether it is current, so the restriction is a filter on them.
"""

from __future__ import annotations

from typing import Sequence

from peoplesearch.core.plan import Constraint, Temporal

from .catalog import JOB, PERSON, CATALOG


def _sql_list(values: Sequence[str]) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in values)


def scoped_text_filter(target: str, text_scoped: Sequence[Constraint], graph: Sequence[Constraint]) -> str | None:
    roles = [c for c in text_scoped if CATALOG.get(c.field).scope == JOB]
    if target != PERSON or not roles:
        return None
    temporal = roles[0].temporal
    parts = ["kind = 'position'"]
    if temporal is Temporal.CURRENT:
        parts.append("is_current = true")
    elif temporal in (Temporal.PAST, Temporal.FORMER):
        parts.append("is_current = false")
    # An employer for the same job narrows it further. Only a hard, positive, resolved employer can.
    for c in graph:
        if (c.field == "employer" and c.resolved and c.required and not c.negate
                and c.temporal == temporal):
            parts.append(f"company_key IN ({_sql_list(c.resolved)})")
            break
    return " AND ".join(parts)
