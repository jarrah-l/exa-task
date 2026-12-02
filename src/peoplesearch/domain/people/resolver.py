"""Entity resolution: attach graph keys to named values in a plan (companies, schools) and canonicalise places.

Runs after either parser, so the LLM only has to name things ("Google"), never know ids.
"""

from __future__ import annotations

from peoplesearch.core.plan import QueryPlan

from .gazetteer import Gazetteer
from .normalize import fold
from .vocab import PLACE_ALIASES


COMPANY_FIELDS = ("employer", "company", "staff_past_employer")
SCHOOL_FIELDS = ("school", "staff_school", "founder_school")


class PeopleResolver:
    def __init__(self, gazetteer: Gazetteer):
        self.gaz = gazetteer

    def resolve(self, plan: QueryPlan) -> QueryPlan:
        for c in plan.constraints:
            if c.field in COMPANY_FIELDS + SCHOOL_FIELDS and c.resolved is None and c.where is None:
                lookup = self.gaz.school if c.field in SCHOOL_FIELDS else self.gaz.company
                keys: list[str] = []
                for name in c.value:
                    keys.extend(lookup(name, fuzzy=True))
                if not keys:
                    # Alternate names the parser adds ("Facebook" for "Meta") often don't exist; only
                    # say so when none of the names is known.
                    plan.notes.append(f"{', '.join(map(str, c.value))}: not a known {c.field}; matching by name only")
                # Keep unresolved names on the constraint; the graph falls back to name matching.
                c.resolved = list(dict.fromkeys(keys)) or None
            elif c.field == "similar_company" and c.resolved is None and isinstance(c.value, dict):
                # Only a confident exact/near-exact hit; otherwise the name+description text is the seed.
                c.resolved = self.gaz.company(c.value.get("name", ""), fuzzy=True)[:1] or None
            elif c.field in ("location", "company_location"):
                c.value = list(dict.fromkeys(v for x in c.value for v in PLACE_ALIASES.get(fold(x), (fold(x),))))
        return plan
