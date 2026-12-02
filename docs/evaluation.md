# Evaluation

How we measured the system, how the eval sets changed during the day, and which decisions the
numbers drove. The harness itself is documented in [evals/README.md](../evals/README.md).

## Principles

These were settled over the day, mostly after something went wrong:

1. **Grade against the corpus, not the world.** A result is relevant if its record meets every hard
   constraint in the query. Missing information counts as not met.
2. **Truth must be at least as smart as the engine.** Title regexes and exact vendor industry labels
   are not acceptable truth for semantic queries. Jarrah, at 13:15: the logic used to build the eval
   set "should not be dumber than the logic in the actual search engine". Exact, code-computed truth
   is used only where the field really is structured (employer, past employer, school).
3. **Diagnose on train, report held-out.** Since 15:22 every set has a frozen 30/70 train/held-out
   split. Failure analysis and tuning look only at train; decisions are made on held-out totals.
4. **Latency is measured cold.** Caches are cleared, on Jarrah's Mac, which is where the service
   runs. Warm numbers are reported only as warm.
5. **Prompt examples must not appear in eval sets.** Checked by hand after two leaks were found.
6. **Paid runs need approval and a cap.** Anything projected over about $10 is flagged first.

## Metrics

| Metric | Definition | Why |
|---|---|---|
| P@K | relevant in top K / K | Standard, but capped when a query has fewer than K answers. |
| R@K | relevant in top K / all relevant | Exact on synthetic sets; relative to the union of found answers on sample sets. |
| capped R@K | relevant in top K / min(K, all relevant) | 1.0 means as good as possible at this K. |
| P@min(K, n) | relevant in top min(K, n) / min(K, n), n = number of true answers | Added at 14:51. The main precision number since then. |
| correct-empty | share of no-answer queries returning nothing | For off-geography queries. |
| empty rate | share of answerable queries returning nothing | Found to be 32 to 44% on samples with the graph on; tracks over-strict parses. |
| latency | p50, p90, p95, share over 1 s | p90 under 1 s is the target. |

P@min was added because P@10 hid progress. Many queries have fewer than 10 answers, so the best
achievable mean P@10 on the synthetic set was 0.70, not 1.0. On P@min, all three backend setups
scored 0.75 on synthetic and 0.49 on roles, which changed the reading of the ablation.

## Eval sets

| Set | Queries | Truth | Origin |
|---|---|---|---|
| `synthetic.jsonl` | 281 (v1); v2 labelled: 238 | Exact for structured templates; LLM-judged for semantic ones in v2 | Generated from corpus records by template. v2 is on the `llm-labels` branch, not yet on `main` |
| `multihop/multihop.jsonl` | 120 | Exact, computed by code from structured fields | 6 templates, 2 to 3 hops (PR 31) |
| `role_semantic.jsonl` | 45 | Heuristic, later LLM | Fuzzy role queries ("sales leaders", "experienced devs") |
| `sample_people.jsonl` | 178 | LLM-labelled (pending) | 190 supplied queries, made answerable |
| `sample_companies.jsonl` | 226 | LLM-labelled (pending) | 247 supplied queries, made answerable |
| `sample_dropped.jsonl` | 148 | none | Supplied queries the corpus cannot answer |

### Synthetic v1 (11:16)

The first set was 281 queries generated from the corpus with a category per query: `graph` (employer
or school relationships only), `text` (titles, industry, keywords), `hybrid` (both), and `no_answer`
(other cities, which must come back empty). Structured truth was exact. Semantic truth used title
regexes and vendor industry labels, which was the fastest thing that worked.

A BM25 baseline over raw records scored P@10 0.25 and R@10 0.33. The first service version (rule
parser, offline embedder) scored P@10 0.34 and R@10 0.36, with 30 of 30 no-answer queries correctly
empty. Hybrid queries were weakest at 0.15.

### Role set (about 12:30)

45 queries aimed at the role-matching change ("sales leaders at salesforce"). Semantic role
matching took R@10 from 0.26 to 0.41 on it. When truth moved to LLM labels, the same change measured
P@10 0.338 to 0.357, inside the ±0.05 noise of a set that size. The heuristic truth had been
rewarding the engine for agreeing with the regex.

### LLM-labelled truth (from 13:15)

`label.py` labels a query in four steps:

1. A strong model turns the query into explicit hard criteria, or marks it unanswerable.
2. The candidate pool is the exact structured part of the query (for example "everyone currently at
   Notion"), or else the whole corpus.
3. A cheap screener reads pools over 60 records, 25 short records per call, and keeps "yes" and
   "maybe".
4. A strong judge grades each survivor criterion by criterion on the full record.

Cost is dominated by screening. About 115 of 217 semantic synthetic queries have the whole corpus
as their pool, which is about 2.5 million query-record pairs across all sets. The pilots chose the
screener:

| Pilot | Finding | Cost |
|---|---|---|
| 1 (about 13:50) | Best screener, `gpt-oss-120b`, kept only 65% of true answers. Gemini blocked by zero-data-retention routing. | $1.67 |
| 2 (14:36) | DeepSeek V4.1 Flash kept 98.9% but projected about $900 with reasoning on. Models used by the engine were excluded as screeners. | |
| 3 (about 15:25) | Union of DeepSeek (reasoning off) and `gpt-5-nano` kept 95.6% and passed 8% to the judge. | |

Projected costs at 15:25 were $125 for synthetic only and about $580 for all sets. Jarrah capped the
synthetic run at $50 (15:48). One OpenRouter provider route for DeepSeek was charging about 10 times
list price; routing to the cheapest provider fixed it. With that and a breadth pre-check, the run
went at about 16 queries a minute and was projected at $33 to $35.

The audit of v1 truth found real errors. For "marketing leaders in venture capital", v1 counted
product marketers at Benchling and OpenAI. "Management consulting" included staffing agencies, and
"Wells Fargo lawyers" included a USF law professor. About 6 of the 18 worst-scoring queries in one
ablation were bad labels, not bad search. The v2 judge prompt judges the substance of a role and the
employer's sector from what the employer does, not from title keywords.

### Synthetic v2 (15:03)

337 queries across 20 templates, split 30/70 within each template. 120 have exact truth (current
company, past company, school, past-then-current, coworkers, companies employing alumni, off-geo).
217 are LLM-judged (roles, roles with seniority or experience, roles in a sector, roles at or ex a
company, company concepts and sectors, sector with size or founding year). Queries whose answer set
ends up under 2 are dropped; queries over 300 are kept as precision-only "broad" queries.

Labelling finished within the $50 cap and is committed to the `llm-labels` branch (not yet merged
to `main`). After queries with fewer than 2 answers were dropped, the set has **238 queries**:

| Truth | Train | Held-out | Total |
|---|---|---|---|
| Exact (structured) | 34 | 86 | 120 |
| LLM-judged answer sets | 25 | 64 | 89 |
| Broad, precision-only (judge on demand) | 11 | 18 | 29 |

The judge was `gpt-5-mini` over pools screened by DeepSeek V4.1 Flash and `gpt-5-nano`. The same
branch has a train-only diagnostic query ("experienced devs in ai companies": 199 relevant of 657
screened in). Headline numbers in these docs have not yet been re-scored against v2.

### Multi-hop set (PR 31)

None of the earlier sets had true multi-hop queries, where a constraint applies to a record reached
through another relation. `evals/multihop/` has 120 queries from 6 templates with 2 or 3 hops, for
example "companies whose C-suite includes a Stanford alum". Truth is computed exactly by code from
structured fields, with the usual frozen 30/70 split (84 held-out). Results are in decision 12 of
[design-decisions.md](design-decisions.md).

### Answerable sample sets (PR 22, 15:04)

The 437 supplied sample queries had no labels, and most could not be answered from an all-SF corpus.
`solvability/` keeps, rewrites or drops each one against a capability profile derived from the
records, with code-run checks, and writes a replacement for each drop:

| | originals | kept | rewritten | dropped | replaced | final |
|---|---|---|---|---|---|---|
| people | 190 | 55 | 98 | 37 | 25 | 178 |
| companies | 247 | 35 | 101 | 111 | 90 | 226 |

The first design (a reasoning model per query, with a 20k-token corpus profile and LLM verification
of 80 records per attempt) was projected at $50 to $60. Jarrah stopped it ("it really shouldn't cost
this much") after about $11. The redesign moved structured checks into code and batched a cheap
model 10 queries per call, and cost $0.78 for the full run. Labelling these sets has not started.

## How the numbers drove decisions

| When | Question | Result | Decision |
|---|---|---|---|
| 12:19 | Can company queries use their staff? | Company-via-staff R@10 0 to 0.80/0.90; overall 0.33 to 0.42 | Ship PR 11 |
| 12:49 | Semantic roles vs title enumeration | Role R@10 0.26 to 0.41 (heuristic truth) | Ship PR 15 |
| 13:30 | Same, on LLM truth | P@10 0.338 to 0.357, inside noise | Keep for generality; stop trusting heuristic truth |
| 14:44 | Which backends matter | Graph 0.45, no-graph best 0.27, graph+vector 0.54 = all three | Keep graph; lexical optional |
| 14:51 | Is P@10 the right metric | Best achievable P@10 is 0.70 | Add P@min(K, n) |
| 15:08 | Zero-shot parser and verifier | Weak-query P@min: main 0.471, zs 0.417, zs+verify 0.525 | Ship zero-shot only with the verifier |
| 15:08 | Local-model hints | hints 0.405, hints+verify 0.510 | Off |
| about 15:20 | Tag threshold | tau 0.7 best on train, held on held-out (0.555 warm) | Default 0.7 |
| about 15:40 | Soft vs hard tags | Train favoured soft; held-out 0.544 soft vs 0.561 hard | Hard |
| about 15:55 | Latency arms, cold | Raw-query vector: p90 971 ms, P@min 0.514 | Default on (PR 24) |
| about 16:05 | Sibling tags | Held-out 0.508 to 0.538, R@20 0.300 to 0.327 | Default on (PR 25) |
| about 16:10 | Lexical with graph on | Held-out 0.62 with or without | Under review |
| 16:47 | Rerank model (PR 21) | 12 models, 344 queries: rerank-2.5 at depth 30 gives role R@10 0.45, p95 373 ms | Merged as options |
| 16:45 | Multi-hop nested plans | Held-out P@min 0.282 to 0.639, then 0.689 single-statement | Merged (PRs 31, 32) |
| evening | Score every graph candidate (PR 28) | Held-out P@min 0.482 vs 0.493, R@20 0.311 vs 0.320; +90 ms, +0.6 GB | Reverted |
| evening | rerank-2.5 vs 3-lite, held-out | R@20 0.355 vs 0.320, half the empty results | Default in PR 28 (pending) |

The soft-tags result is the clearest case for the held-out rule: it would have shipped on train.

## Error analysis

Precision losses on train, grouped at 14:51:

1. **Loose industry matching.** Substring or nearest-label matching admitted unrelated companies.
   Fixed by the tag resolver with a threshold, and compound splitting.
2. **A stated constraint dropped or loosened.** For example "senior" becoming a soft hint, so plain
   account executives outranked senior ones (role-seniority 0.45 vs 0.64 on main). Fixed by
   making closed values required when the query names them.
3. **Wrong entity type.** A role noun followed by a company type returned companies instead of
   people. Fixed in the prompt guidance: role nouns target people.
4. **Keyword-level role meaning.** Text search matching words rather than roles. Partly addressed
   by the verifier.

Recall losses on train, found at about 16:15, are the current focus. Held-out R@10 is about 0.24:

- Text search inside a graph candidate set is limited to 240 hits, against 770 to 1,935 graph
  candidates for broad queries, so many true candidates never get a text score. Scoring nearly all
  of them was tried in PR 28 and reverted: held-out P@min 0.482 vs 0.493 and R@20 0.311 vs 0.320,
  within noise, for about 90 ms more text time and 0.6 GB more peak memory. The cap was not the
  bottleneck it looked like on train.
- A hard "senior" filter excludes people whose title says "Staff" or "Principal" but whose recorded
  seniority is different.
- School names that do not resolve to the corpus spelling.

Tag coverage (the share of true company answers whose tags the resolver admits) was measured
separately: labels alone 0.55, tags 0.68, labels or tags 0.74, adding descriptions 0.85. A tiered
concept-coverage prototype (T0 to T4) reached 0.60, 0.61, 0.69, 0.77 and 0.87; T4 (descriptions)
dropped precision on some sectors to 0.17, so only T0 to T3 filter and T4 can only rank.

## Running evals

- Locally or in the cloud: `python run_eval.py --sets sets/*.jsonl --endpoint http://localhost:8000/search`.
  Since PR 26 queries run in parallel, and changing only the metric re-scores cached results for
  free. A cloud environment with OpenRouter access ran 526 queries in 85 s.
- Backend ablation: `./scripts/ablation.sh`.
- Cold latency: `scripts/latency.py`, after clearing the disk caches.

Spend on the shared OpenRouter key was about $47 by 16:18, most of it on labelling.
