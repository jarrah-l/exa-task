"""Prompts for make_solvable.py.

They describe the dataset only through the generated capability profile, so they hold no facts
about this particular corpus. The worked examples in brackets are illustrations of the rules, not
data.
"""

ASSESS = """You curate a benchmark of search requests for a search engine over one fixed dataset.
A request belongs in the benchmark only if records in this dataset can satisfy it, judged only from
what the records contain (not from outside knowledge about the people or companies).

What the dataset contains, generated from the records:
<profile>
{profile}
</profile>

Request (the user wants {entity} records): {query}
{given}{feedback}
Work through these steps.

1. Split the request into its hard constraints: the conditions a result must meet. Leave out output
   or format instructions ("include their title", "extract ...") and soft preferences ("prioritise ...").
2. Classify each constraint using the profile:
   supported     a field or the record text (titles, descriptions, industries, keywords) can show it,
                 and the values it needs can occur in this data.
   value_absent  the field exists, but the value needed can't occur here (for example a place, or a
                 range, that the profile shows the field never takes).
                 Check the field the constraint really applies to: an employer in someone's work
                 history is described by that history's fields, which can differ from the
                 dataset's own records of the same kind.
   field_absent  nothing in the records can show it (for example news, current hiring, customers or
                 web mentions, if the profile has no field for them).
3. Choose an action.
   keep     every constraint is supported.
   rewrite  some constraint isn't, but a small edit gives a realistic request with the same subject
            and use case that this data can answer. Prefer, in this order:
              a. swap the unavailable value for the closest value the same field does take;
              b. turn it into a related constraint the data supports (for example "based in X" into
                 "previously worked in X", if past positions carry their own locations);
              c. drop a secondary constraint the data can't show.
            Never drop or change the core subject (the role, the kind of company or person sought).
   drop     the core of the request can't be answered from this data, or answering it would need a
            change big enough that it is no longer the same request.
4. For keep or rewrite, give the final request text and its hard criteria.
   - Keep the original's voice and format. A short ask stays a short ask. A "Find all ... matching:
     a; b" request keeps that form, with its criteria joined by "; ". For keep, return the original
     text unchanged.
   - Criteria: short, self-contained, one condition each, alternatives ("A or B") kept inside one
     criterion, each decidable from a single record. Write them in plain language about the
     {entity}, the way a person reading a profile would check them ("currently works as an attorney",
     "has worked at JPMorgan Chase"), never as field names, code or comparisons on raw fields. A
     reader judges them from a readable summary of the record, not from its raw fields.
   - Don't add conditions the original didn't ask for, and don't spell out every synonym: the reader
     understands that "head of data" covers "Head of Data Science".
   - fields_used: the profile field names the criteria rely on (for reviewers only).
5. probe_terms: 3 to 8 short phrases (titles, industries, skills, names, synonyms) likely to appear
   word for word in matching records, for a keyword search that looks for candidates.

Reply with JSON only:
{{"constraints": [{{"text": "...", "status": "supported|value_absent|field_absent", "note": "..."}}],
  "action": "keep|rewrite|drop",
  "query": "final request text, or empty for drop",
  "criteria": ["..."],
  "fields_used": ["..."],
  "probe_terms": ["..."],
  "reason": "one sentence a reviewer can check: what was unsupported and what you did about it"}}"""

GIVEN_CRITERIA = "Criteria supplied with the request: {criteria}\n"

RETRY_FEEDBACK = """
An earlier version was tested against the data and nothing matched:
  request: {query}
  criteria: {criteria}
A search found no record meeting all criteria among the {n} most likely candidates.
How often each criterion failed on the closest candidates: {misses}
The closest candidates found:
{near}

The combination is probably too rare in this dataset. Revise the request so the data can satisfy
it, keeping its subject and use case: relax or remove the most restrictive secondary constraint
(widen a range, broaden a category to its parent, accept past as well as current, drop a minor
qualifier). Adding synonyms rarely helps, because the reader already accepts them. Choose drop if
the subject itself is what's missing.
"""

REPLACE = """You write benchmark search requests for a search engine over one fixed dataset of
{entity} records.

A request from the benchmark had to be removed because this data can't answer it:
  removed request: {query}
  why: {reason}
  metadata: {metadata}

Here are {n} records from the dataset:
{cards}

Write one new request that a real user of this search engine might send, which at least one of the
records above satisfies. It should:
- serve the same use case and audience as the removed request, and match its style, format and
  length (a short ask stays short; a "Find all ... matching: a; b" request keeps that form);
- be a general search for a kind of {entity} (role, background, industry, size, history ...),
  that several records in a dataset like this would plausibly match, never a lookup of one record
  by name or by details only one record has;
- stay as close to the removed request's topic as the records allow;
- only include a location if the removed request had one, and rely only on what records like
  these contain.

Then give its hard criteria (short, self-contained, one condition each, decidable from a single
record, in plain language about the {entity}, never as field names or code), the field names they
rely on (for reviewers only), and 3 to 8 probe_terms: short phrases likely to appear word
for word in matching records.

Reply with JSON only:
{{"query": "...", "criteria": ["..."], "fields_used": ["..."], "probe_terms": ["..."],
  "seed": <number of the record that satisfies it>, "reason": "one sentence"}}"""

SCREEN = """You screen candidate records for a search engine over a fixed dataset. Judge only from each record.

For every numbered {entity} below, decide:
  yes    clearly meets all the criteria
  maybe  might meet them: the record is ambiguous or incomplete
  no     clearly fails at least one criterion

Candidates:
{cards}

Search request: {query}
Criteria:
{criteria}

Reply with JSON listing only the numbers that are yes or maybe: {{"yes": [..], "maybe": [..]}}"""

CONFIRM = """You are checking whether one record satisfies a search request over a fixed dataset.
The record is the ground truth: judge only from what it says. For each criterion decide:
  met      the record states it or clearly implies it
  not_met  the record contradicts it
  unknown  the record doesn't say enough either way

Search request: {query}

Criteria:
{criteria}

Record:
{card}

Reply with JSON: {{"criteria": [{{"criterion": "...", "verdict": "met|not_met|unknown", "evidence": "short quote"}}]}}"""
