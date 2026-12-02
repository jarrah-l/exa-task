"""Prompts for make_solvable.py.

They describe the dataset only through the generated capability profile, so they hold no facts
about this particular corpus. The bracketed examples illustrate the rules; they aren't data.

QUERY_TYPES is the one eval-specific list: the query styles the benchmark must keep enough of,
so the report can show coverage. Edit it freely; nothing else depends on its contents.
"""

QUERY_TYPES = {
    "category_concept": "a kind of company or field named as a concept, including short ones (ai, fintech, crypto, climate tech)",
    "vague_qualifier": "a fuzzy qualifier (experienced, senior, leaders, large, top)",
    "role_level": "a role combined with a level or seniority (experienced devs, VP of sales)",
    "named_entity": "a named employer, school or former employer",
    "structured_filter": "a numeric or categorical filter (size band, founding year, revenue, funding, location)",
}

_RULES = """Rules for the criteria:
- Hard criteria only: conditions a result must meet. Leave out output or format instructions
  ("include their title", "extract ...") and soft preferences ("prioritise ...").
- Plain language about the {entity}, the way a person reading a profile would check them
  ("currently works as an attorney", "has worked at JPMorgan Chase"), never field names or code.
- They describe the final request exactly: every condition in it, nothing it dropped, and no notes
  about what was changed (that belongs in the reason).
- One condition each; alternatives ("A or B") stay inside one criterion. Don't add conditions the
  request didn't ask for, and don't list synonyms: the reader knows "head of data" covers "Head of
  Data Science".

Checks: for a criterion that hinges on a literal value a record must contain (a place, a named
company or school, a category value, a number range), add checks that code will run over the raw
records: {{"criterion": <index from 0>, "field": "<field path from the profile>", "any_of": ["<substring>", ...]}}
or {{"criterion": <i>, "field": "<field path>", "min": <number or null>, "max": <number or null>}}.
Substring matching ignores case, so give the short distinctive form ("JPMorgan", "Texas", "Naval Academy").
A criterion's wording and its checks must test the same thing: if a check tests an employer's
headquarters, the criterion must say "works at a company headquartered in X", not "based in X".
Number criteria from 0. Several checks on one criterion must all hold; a record passes the request if it passes every
checked criterion. Skip checks for fuzzy criteria (roles, seniority, loosely described industries):
a reader judges those."""

CLASSIFY = """You curate a benchmark of search requests for a search engine over one fixed dataset of
{entity} records. A request belongs in the benchmark only if records in this dataset can satisfy it,
judged only from what the records contain.

What the {entity} records contain, generated from the data:
<profile>
{profile}
</profile>

For each numbered request below:
1. Split it into hard criteria and classify each against the profile:
   supported     a field or the record text can show it, and the values it needs can occur here.
   value_absent  the field exists but never takes the value needed (a place, a range the profile
                 shows it never has). Check the field the constraint really applies to: an employer
                 in someone's work history is described by that history's fields.
   field_absent  nothing in the records can show it (news, current hiring, customers, web
                 mentions, if the profile has no field for them).
2. Choose an action:
   keep     every criterion is supported. Return the original text unchanged.
   rewrite  a small edit makes it answerable with the same subject and use case. Prefer: swap an
            unavailable value for the closest value the same field takes; turn it into a related
            supported constraint ("based in X" into "previously worked in X" when past positions
            carry locations); drop a secondary constraint the data can't show. Keep the original's
            wording, voice and format everywhere else: a short ask stays short, a "Find all ...
            matching: a; b" request keeps that form.
   drop     the core subject can't be answered from this data.
3. Tag its query types (any that apply): {types}

{rules}

Requests:
{requests}

Reply with JSON only:
{{"results": [{{"n": <request number>, "statuses": ["supported|value_absent|field_absent", ...],
  "action": "keep|rewrite|drop", "query": "final text, empty for drop", "criteria": ["..."],
  "checks": [...], "types": ["..."], "reason": "one sentence: what was unsupported and what you did"}}]}}"""

FIX = """You curate a benchmark of search requests over one fixed dataset of {entity} records.
Code ran each request's checks over every record, and no record passed all of them, so the
requests can't stand as written.

What the {entity} records contain, generated from the data:
<profile>
{profile}
</profile>

For each request you get its criteria, its checks, and how many records passed each checked
criterion on its own. A criterion with 0 passes either names a value the data doesn't have, or
its check uses the wrong field or spelling: fix the check if so. If every criterion passes alone
but not together, the combination is too rare: relax or remove the most restrictive secondary
constraint (widen a range, broaden to the parent category, accept past as well as current, drop a
minor qualifier), keeping the subject, use case and as much of the original wording as possible.
Choose drop if the subject itself is what's missing.

{rules}

Requests:
{requests}

Reply with JSON only:
{{"results": [{{"n": <request number>, "action": "rewrite|drop", "query": "...", "criteria": ["..."],
  "checks": [...], "types": ["..."], "reason": "one sentence"}}]}}"""

REPLACE = """You write benchmark search requests for a search engine over one fixed dataset of {entity}
records. Some requests had to be removed because the data can't answer them. For each removed
request below, write one replacement that:
- serves the same use case and audience, in the same style, format and length (a short ask stays
  short; a "Find all ... matching: a; b" request keeps that form), and stays as close to its topic
  as the example records allow;
- at least one of its example records satisfies, while being a general search for a kind of
  {entity} that several records would plausibly match, never a lookup of one record;
- only includes a location if the removed request had one.

Tag its query types (any that apply): {types}

{rules}

{requests}

Reply with JSON only:
{{"results": [{{"n": <request number>, "query": "...", "criteria": ["..."], "checks": [...],
  "types": ["..."], "seed": <number of the example record that satisfies it>, "reason": "one sentence"}}]}}"""

REFINE = """You curate a benchmark of search requests over one fixed dataset of {entity} records.
The requests below were labelled: a judge checked every likely record against their criteria and
found too few matches (often none). For each you get the original request, the current version,
its criteria, and the judge's verdicts on the nearest candidates: per criterion, how often it was
met, not met or unknown, with quotes from records that failed it.

What the {entity} records contain, generated from the data:
<profile>
{profile}
</profile>

For each request, decide:
  rewrite  relax or remove the criterion that kills the matches (the one most often not met),
           keeping the subject, use case and as much of the original wording as possible: widen a
           range, broaden to the parent category, accept past as well as current, drop a minor
           qualifier or a location the data can't show. If the current criteria don't match the
           current request (a stale condition, or notes about an earlier edit), fix that too.
  drop     the subject itself is what's missing from this data.

Tag its query types (any that apply): {types}

{rules}

Requests:
{requests}

Reply with JSON only:
{{"results": [{{"n": <request number>, "action": "rewrite|drop", "query": "...", "criteria": ["..."],
  "checks": [], "types": ["..."], "reason": "one sentence: which criterion failed and what you changed"}}]}}"""
