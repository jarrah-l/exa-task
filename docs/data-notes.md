# Data notes: corpus vs. sample queries

Issues with the provided corpus and query sets that affect what the system can return. The
pipeline does **not** work around them. Hard constraints are applied strictly, and a query with no
true answer in the corpus returns an empty result with a note.

## 1. The corpus is San Francisco only; most queries are not

- All 5,000 people have `location_city = San Francisco`, and all 5,000 companies are HQ'd in San Francisco.
- Only 9 of the 190 person queries mention SF or the Bay Area. Many name somewhere else, for example:
  - "senior backend engineers in Berlin"
  - "google or yandex or yahoo engineers based in zurich"
  - "engineers at service now based in seattle"
  - "full stack develo0epr with react and node js experience based in london"
  - "CTOs at CPG companies in Switzerland"
- Company queries likewise often require a non-SF HQ, or facts the records do not contain (for
  example "public anti-money laundering enforcement action in the past 36 months").

**Effect:** for these queries the correct answer from this corpus is empty, so precision/recall@K on
them measures nothing about ranking quality. Suggest either filtering the eval set to queries that
are answerable from the corpus, or treating "correctly empty" as its own metric.

**Possible extensions (not built):** geographic broadening as an explicit, opt-in step (Berlin →
Germany → Europe) and "suggested queries" in the response ("40 senior backend engineers in SF").

## 2. The edge file covers a fraction of employment history

`person_company_edges.csv` has 14,177 edges, only to the 5,000 in-corpus companies, with an empty
`title` column. The profiles' `experience` lists hold ~49,000 positions across ~26,000 employers
(e.g. 21 people currently at Google, which has no company record). The graph is built from
`experience`; out-of-corpus employers become stub `Company` nodes (`in_corpus = false`) carrying the
company snapshot embedded in each position. Only in-corpus companies are returned as company results.

## 3. No ground truth

None of the 437 sample queries has labelled answers. The `*_2` files carry a `criteria` list per
query, which can serve as a grading rubric.

## 4. Smaller quirks handled at ingest

- All scalars are strings ("282", "1"); cast on load.
- `active_experience_company_id` disagrees with the position flagged active for 691 people; we trust the position flag.
- `inferred_skills` is noisy (median 103 per person, includes words like "across"); not used as a filter.
- 8,784 positions have a company name but no id; they are keyed by normalised name (`n:<name>`).

## 5. Duplicate profiles

93 LinkedIn profiles appear under 2–3 person ids each (94 extra ids) with identical content. Ingest keeps
the first id per `linkedin_url` and lists the others in the person's `duplicate_ids`, which results show
in `display`. Graders that expect a dropped id should treat any id in `duplicate_ids` as a match.
