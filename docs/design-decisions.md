# Design decisions

Each entry gives the decision, what we considered instead, and the evidence. Numbers are from the
eval sets described in [evaluation.md](evaluation.md). Unless stated otherwise, "held-out" means
the frozen 70% held-out split and "P@min" means P@min(10, n), where n is the number of true answers.
Where a decision was later reversed, the entry says so.

## 1. Two stores: a graph and a hybrid text index

**Decision.** Neo4j for relationships and structured fields; LanceDB for dense and BM25 text search
over profiles, positions and company descriptions. Graph candidates restrict text search, and the
two rankings are fused.

**Alternatives.** A single search engine (OpenSearch, Pinecone, or LanceDB alone) with structured
fields as filters. Jarrah asked about OpenSearch and Pinecone during planning.

**Why.** Many queries are about relationships between records rather than text in one record:
"former Intuit employees now at Databricks", "companies that hired ex-Uber people", "which companies
hired the most from Meta". With a flat index these need the same data denormalised into every
document in several shapes, plus application-side joins. In a graph they are a short Cypher pattern.
Text search is still needed for roles, topics and descriptions.

**Evidence.** The backend ablation on the Mac (PR 9, synthetic set, R@10):

| Backends | R@10 |
|---|---|
| graph only | 0.45 |
| best combination without graph | 0.27 |
| graph + vector | 0.54 |
| graph + vector + lexical | 0.54 |

On the role set, vector beat lexical (0.40 vs 0.37). Later, with the graph on, adding lexical changed
nothing on held-out (P@min 0.62 either way). Lexical stays in because it costs little and helps exact
names and rare terms, but it is a candidate for removal.

**Cost.** Two stores to run and keep in sync, and a join on entity id at query time. Ingest writes
both in parallel and takes seconds with a warm embedding cache.

## 2. Build the graph from profile histories, not the edge file

**Decision.** Positions come from each profile's `experience` list. Employers with no company
record become stub `Company` nodes.

**Why.** `person_company_edges.csv` has 14,177 edges, only to in-corpus companies, with empty titles.
`experience` has about 49,000 positions across about 26,000 employers. Google has no company record
but 21 current employees in the corpus. Using the edge file would have made "people who work at
Google" return nothing.

## 3. Strict filters, no relaxation

**Decision.** A required constraint is never dropped or loosened. If nothing matches, the result is
empty and `notes` says which constraint failed. Strict filters on sparse fields (funding 40% filled,
revenue 59%, founding year 83%) add a note with the exclusion rate.

**Alternative.** The first version had a relaxation order (`relax_order` in the catalog) that
dropped constraints one by one until something matched.

**Why.** Every person and company in the corpus is in San Francisco, while 119 of 437 sample queries
name somewhere else. Relaxing "engineers in Berlin" to "engineers" returns plausible-looking wrong
answers and hides the data problem. Jarrah removed relaxation at 11:29 and asked that the location
mismatch be treated as a data issue ([data-notes.md](data-notes.md)). Geographic broadening and
suggested queries remain possible as explicit, opt-in features.

## 4. An LLM parser with a fast model, raced against a fallback

**Decision.** `gpt-oss-120b` on OpenRouter, pinned to Cerebras then Groq, produces the plan. A
fallback that only recognises corpus company and school names runs alongside. The LLM wins if it
answers within 650 ms.

**History.** The first version used a rule-based parser (keyword lists, title patterns) with the LLM
racing it. The rule parser and its hand vocabulary were deleted in PR 20 as part of the zero-shot
work (decision 6).

**Model choice.** In the round-8 latency run, `gpt-oss-20b` cut p50 to 492 ms but held-out P@min
fell to 0.478 against 0.514. Pinning Cerebras explicitly gave nothing, because it already served
118 to 122 of 122 requests. Raising `max_tokens` to 1,500 stopped reasoning tokens from truncating
some plans.

**Known gap.** About 9% of cold queries missed the parse deadline in round 5, and the fallback plan
is much weaker. Late answers are cached, so the second run of the same query gets the LLM plan.

## 5. Match roles by meaning, not by enumerated titles

**Decision.** A role phrase ("sales leaders", "experienced devs") is searched semantically over the
position chunks of the same job the graph matched. Seniority and function refine it: they are
required only when the query names them ("senior", "in sales") and are soft boosts otherwise.

**Alternatives.** The LLM first returned literal title phrases to match, which made "sales leaders
at salesforce" return 1 result. PR 8 switched to function plus seniority snapped to vocabulary
values. Jarrah objected to any enumeration of titles (12:10), which led to semantic matching (PR 15).

**Evidence.** On the 45-query role set with heuristic truth, R@10 went from 0.26 to 0.41. With
LLM-judged truth the gain was smaller and inside noise (role P@10 0.338 to 0.357), so this was kept
for being more general rather than for a measured win.

**Related finding.** The corpus records most staff and principal engineers as "Senior", so a hard
seniority filter on "staff" loses true answers. This is one reason closed values are soft unless named.

## 6. Zero-shot query understanding instead of hand-written rules

**Decision.** No per-query prompt rules, keyword lists, or patched substring logic. The prompt is
generated from the schema and the data (closed-value lists, numeric spreads). Concepts are linked to
corpus values by embeddings. Domain wording lives in `domain/people/prompt.toml` as data.

**Trigger.** "experienced devs from ai companies" failed because "ai" matched as a substring of
industry labels, so 8,673 of 26,844 employers counted as AI companies. PR 18 fixed it with a
word-boundary patch and extra prompt rules. Jarrah rejected it at 14:13: they wanted something "more
horizontal, more generalised, more SMART, more zero-shot". PR 18 was closed and PR 20 replaced the
approach.

**What PR 20 built.**
- Ingest builds a tag vocabulary from company industries and categories, embeds every value, and
  writes field statistics and `years_experience`.
- `TagResolver` keeps tag values within cosine 0.7 of the phrase the LLM wrote ("artificial
  intelligence", never "ai").
- The rule parser and hand vocabulary were deleted; a gazetteer-only fallback replaced them.
- The verifier (decision 9) was added in the same PR.

**Evidence.** On 122 queries the old stack did badly on (P@min): main 0.471, zero-shot alone 0.417, zero-shot plus
verifier 0.525. The zero-shot parse alone was worse; the gain came with the verifier. After the
follow-up fixes, held-out P@min was 0.488 without the verifier and 0.555 with it (warm caches).

## 7. Tag constraints stay hard; widen recall with data, not a lower threshold

**Decision.** Tag matches filter. Recall is widened by splitting compound concepts into one phrase
each and by admitting "sibling" tags that mostly co-occur with the matched ones
(`PS_TAG_SIBLING_SHARE=0.5`, learned from co-occurrence across companies).

**Pending (PR 28).** Siblings will be admitted on the 95% Wilson lower bound of their overlap share
instead of the raw share. Tags carried by one or two records passed at 1.0, so "ai companies" pulled
in about 300 siblings ("microsoft word", "rfp").

**Evidence.**
- `tau` 0.6 to 0.7 gained 0.04 to 0.05 P@10 on train and held on held-out.
- Soft tags (rank instead of filter) won on train but lost on held-out (0.544 vs 0.561), so they were
  dropped.
- Compound splitting took tag coverage from 0.68 to 0.75. "fintech and financial services" against
  "financial services" scores only cosine 0.64 as one phrase.
- Siblings raised held-out P@min from 0.508 to 0.538 and R@20 from 0.300 to 0.327. A 2% frequency cap
  on admitted tags was tried and left off.

## 8. Value linking by embeddings, with OpenAI embeddings only

**Decision.** `text-embedding-3-small` through OpenRouter for documents and queries. Local models
(fastembed, wordllama, bge-small) were removed from the default path.

**Why.** Early ingest used fastembed on CPU. With `parallel=0` it used 30 GB of RAM and crashed the
Mac; a capped run was projected at over 50 minutes. Jarrah approved API embeddings at 11:56.

**Evidence from the value-linking probe (15:03).** Share of concepts linked to the right corpus value:

| Method | industry | department | level | latency |
|---|---|---|---|---|
| OpenAI embedding | 0.59 | 0.79 | 0.80 | about 400 ms |
| bge-small, local | 0.55 | 0.79 | 0.73 | about 2 ms |
| BM25 | 0.35 | 0.25 | 0.11 | |

A local model is allowed for query-time lookups if evals justify the latency saving. The one test of
local-model value hints in the prompt (arms "hints" and "hints+verify") scored 0.405 and 0.510
against 0.417 and 0.525 without them, so it stays off.

## 9. Add a reranking verifier under a hard deadline

**Decision.** `mongodb/rerank-3-lite` rescores the top 30 fused candidates' evidence cards against
the raw query, blended 50/50 with the fused score, inside a 1,000 ms total budget.

**History.** The original plan left out reranking because it was not expected to fit in 1 second.
Jarrah wanted it if latency allowed and evals proved it. The verifier was the largest single gain
in the zero-shot work (decision 6). Depth 30 beat 50 cold (held-out P@10 0.499 vs 0.482) because
the larger batch timed out more often.

**Model comparison (PR 21, merged).** PR 21 compared 12 OpenRouter rerank models over 344 queries
on the Mac, for about $4.60, and added per-request overrides (`?rerank=<model>|none`, `rerank_depth`,
`rerank_weight`, `rerank_chars`, `deadline_ms`), a per-document score cache, and cost reporting in the
response. Findings:

- On the 45 fuzzy-role queries, reranking lifts R@10 from 0.39 to about 0.45 and P@5 from 0.41 to
  about 0.50. Graph-only queries move by ±0.01.
- No model gets rerank p95 under 300 ms at a useful depth, because one OpenRouter round trip is
  already about 250 ms.
- The best setting was `mongodb/rerank-2.5` at depth 30 with 300-character cards: R@10 0.45, p50/p95
  291/373 ms, $0.00008 per query. Qwen3 0.6B was worse than no rerank. Cohere v3.5 and 4 cost 10 to
  15 times more for no gain. Nemotron scored best but is rate-limited.
- Richer cards (up to 400 characters of profile summary or company description) are opt-in
  (`PS_VERIFY_RICH_CARDS`, `PS_VERIFY_MAX_CHARS`). The default card is unchanged.

**Pending (PR 28): rerank-2.5 by default, with a guaranteed 400 ms.** On held-out, rerank-2.5 beat
3-lite on R@20 (0.355 vs 0.320) and halved the empty results, with rerank p95 about 420 ms. Cold, the
verifier had been skipped on 9 to 17 of 85 held-out queries because parse and retrieval used up the
1 s budget. `PS_VERIFY_MIN_MS=400` gives the verifier 400 ms even when that takes the request past
1 s. Jarrah chose a reranker that always runs over a strict 1 s p90 (2026-12-02). Until PR 28
merges, `main` still runs 3-lite under the strict budget.

## 10. Latency: overlap the embedding with the parse

**Decision.** Vector search embeds the raw query, which starts with the request, rather than the
plan's `text_query`, which can only be embedded after the parse (`PS_VECTOR_FROM_QUERY`, on).

**Evidence (round 8, cold, 122 queries):**

| Arm | p50 / p90 / p95 ms | held-out P@min | Notes |
|---|---|---|---|
| A: defaults then | 888 / 998 / 1,047 | 0.495 | |
| B: vector from raw query | 783 / 971 / 984 | 0.514 | Verifier ran on 112 of 122. Adopted. |
| C: speculative text search | p50 979 | 0.527 | 57 verifier timeouts. Off. |
| D: vocabulary hints | worse | | Off. |
| E: Cerebras pinned | no change | | Already served almost all requests. |
| F: gpt-oss-20b | p50 492 | 0.478 | Quality loss. |

B was the only arm that met the p90 target, and it also scored higher. Total spend for the run was $4.53.

## 11. Reciprocal-rank fusion rather than score mixing

Graph "scores" are counts and priors; text scores come from a hybrid reranker. Their scales are not
comparable, so fusion uses ranks only (RRF, k=60). The graph rank is down-weighted to 0.35 when a
text query exists, because order inside a filtered candidate set says little. Soft-constraint
matches add a bonus that reorders but rarely dominates. The weights are starting values; only the
soft bonus is exposed for tuning.

## 12. Counting and multi-step relations come from the schema

"Which companies hired the most people from Meta" is a counted constraint: rank companies by the
number of staff with Meta as a past employer. PR 19 first wired this to specific fields, then
generalised it: any field on a related record (a "scope" in the schema) can be counted. Hiring verbs
are never read as company names.

**Multi-hop: nested plans (PRs 31 and 32, merged; PR 33 pending).** Queries such as "companies
whose C-suite includes a Stanford alum" or "people working at companies founded by former Uber
employees" had no structured form. The parser fell back to one-hop shortcut fields
(`staff_past_employer`, `founder_school`) or to text search.

- A field that links to another entity type (`links` in `schema.toml`) accepts `op: "where"`, whose
  value is a plan over the linked type, up to depth 3. The prompt offers it from the schema, so any
  path the schema allows works without a dedicated field.
- Job facts (seniority, function) inside an `employee` nested plan are checked on the linking job.
  "Founded by ex-Googlers" means a Founder job at this company plus a former Google job.
- PR 31 executed nested plans innermost first, one round trip each. PR 32 compiles structural nested
  plans into a single Cypher statement, with each nested plan as a `CALL` prelude that collects keys,
  so the outer match starts from an index seek. An inline `EXISTS` form was tried first and
  re-evaluated the nested pattern for every outer row (up to 2 s).
- PR 33 (pending) starts each prelude from the entities it names rather than from every company.
  Warm graph step for "people who work alongside former LendingClub employees": 402 ms to 3 ms. It
  also stops dropping text facts inside nested plans ("ex-Google **engineers**"). Its cloud
  regression run is pending.

On the 120-query multi-hop set (84 held-out), held-out P@min(10, n) went from 0.282 on `main` before
PR 31 to 0.639 with nested plans and linking-job checks, and 0.689 (R@10 0.603, from 0.273) with the
single-statement form. The data labels founder-CEOs "Founder" rather than "C-Level", so "C-level
executives at companies founded by ex-Google employees" is correctly empty.

## 13. Duplicate profiles are collapsed at ingest

93 LinkedIn profiles appear under 2 to 3 person ids with identical content. Ingest keeps the first id
per `linkedin_url` (5,000 to 4,906 people) and lists the others in `duplicate_ids`. The evals map
duplicates to the canonical id so a returned duplicate is not scored as wrong.

## 14. Persistent caches for embeddings and parses

Query embeddings and LLM parses are written to disk (PR 16). This makes eval re-runs cheap (a warm
re-run of the full ablation took 3.6 minutes) and lets late parses help the next request. Latency
claims are always made on cold runs, with caches cleared.

## 15. One command, Docker only

The Mac had no Xcode command line tools, so no `git` or `make`. `run.sh` needs only Docker, shows
ingest progress, and caps memory (API 4 GB, Neo4j 2 GB). The ingest embedding cache saves every
1,024 texts so an interrupted ingest resumes.

## 16. A trace in every response, and a UI over it

`?debug=true` records each stage (parse, resolve, route, expand, Cypher, graph, text, fuse,
verify) with timings and the ranked lists before fusion. The UI at `/` shows them side by side,
with the query and settings in the URL. Most of the failure analysis during the day was done by
reading these traces.
