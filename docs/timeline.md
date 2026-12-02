# Timeline of 2026-12-01

All times are US Pacific. Work ran in parallel threads (pipeline, evals, ablation, zero-shot, sample
solvability, rerank, debug UI, latency, multi-hop, text queries), so phases overlap. PR numbers link
the narrative to the code; merge times are in the table at the end.

## 10:42 to 11:04: plan

Jarrah asked for a work plan. The plan, delivered at 10:46, proposed:

- Neo4j for relationships plus LanceDB for hybrid text search.
- A rule-based parser with an LLM racing it under a 650 ms deadline.
- No reranking, on the assumption it would not fit a 1 s budget.
- Building the graph from profile histories, because the edge file only covers in-corpus companies.
- Treating the all-San-Francisco corpus and the unlabelled sample queries as known data problems.

Jarrah asked why not OpenSearch or Pinecone, and pushed for faster turnaround using their OpenRouter
key. At 11:04 they approved the plan with code requirements: Python, human-readable, comments only
for non-obvious choices, domain-specific logic in its own layer, one-command start, `GET /search`,
RAG later.

## 11:06 to 11:31: evals and the first service

- An eval thread started in parallel. It fixed the grading unit (one entity id, binary relevance
  against the corpus) and Jarrah decided company-type queries return companies (11:11).
- 11:16: 281 synthetic queries plus the 437 samples, a BM25 baseline (P@10 0.25, R@10 0.33). PR 1.
- 11:20: the first service as a draft (PR 2): core pipeline, both stores, domain layer, rule parser.
- 11:23 to 11:29: Jarrah asked how constraint relaxation worked, then had it removed. Hard
  constraints became strict, and the location mismatch was recorded as a data issue.
- Cloud test with the rule parser: p50 122 ms, p95 271 ms. Baseline P@10 0.34, R@10 0.36; hybrid
  queries weakest at 0.15; 30 of 30 no-answer queries correctly empty. PR 2 merged at 11:33.

## 11:37 to 11:59: getting it to run on the Mac

This took longer than it should have.

- 11:37: local embedding with fastembed (`parallel=0`) used 30 GB of RAM and crashed the Mac. PR 3
  made it single-process with chunked writes and added Docker memory caps.
- 11:40: the Mac had no Xcode command line tools, so no `git` or `make`. PR 4 added `run.sh`, which
  only needs Docker. Docker Desktop was installed through a Remote Control session. The arm64 image
  build failed on a test-only dependency, which was dropped from the image.
- CPU embedding inside Docker was projected at over 50 minutes and cancelled. At 11:56 Jarrah
  approved OpenAI embeddings through OpenRouter (8 concurrent requests of 256 texts), with a
  resumable cache. PR 4 merged at 11:59.

## 12:00 to 12:20: first real runs

- 12:00: the data audit. 93 duplicate profiles; no person-to-person edges; 119 of 437 sample
  queries name a place outside SF and about 80 need data the records do not hold; Google has no
  company record but 21 current employees.
- 12:05: the stack ran on the Mac. Ingest 134 s at 3.1 GB peak. Cold queries 0.7 to 1.4 s, warm
  20 to 85 ms.
- PR 5 collapsed duplicates (5,000 to 4,906 people); PR 6 fixed eval ids to match; PR 7 removed
  redundant embedding calls from "companies like X".
- "sales leaders at salesforce" returned 1 result: the LLM was asked for literal title phrases.
  PR 8 moved to function plus seniority. At 12:10 Jarrah objected to enumerating titles at all,
  which led to semantic role matching (draft PR 10, later PR 15).
- PR 9 added a per-request backend switch and the ablation runner. First cloud ablation: graph plus
  text R@10 0.33 against at most 0.26 for any single store.
- 12:19: PR 11 answered company queries through their people ("companies that hired ex-Uber
  people"): that slice went from 0 to R@10 0.80/0.90, overall R@10 0.33 to 0.42.

## 12:49 to 13:52: semantic roles, LLM truth, caches

- 12:49: semantic roles on the Mac. Role set R@10 0.26 to 0.41, synthetic 0.43 to 0.47, p95
  1,134 ms. An ingest out-of-memory was fixed (re-ingest 6.5 s at 1.5 GB).
- 12:55: PR 12 embedded the likely text query in parallel with the parse.
- 13:15: Jarrah ruled out title-regex truth and local word-vector models, and asked that
  measurement happen on the Mac. This started LLM-labelled truth.
- PR 13 (OpenAI embeddings only), PR 14 (notes on sparse fields), PR 15 (semantic roles on the same
  job as the matched employer), PR 16 (persistent disk caches). PR 10 was closed in favour of 15.
- Re-measured on LLM truth, semantic roles were only slightly better (role P@10 0.338 to 0.357),
  within noise.
- 13:46: a vector-only ablation run took the API out of memory. LanceDB was doing a flat scan over
  54k vectors and returning the vector column, adding about 0.25 GiB per 25 queries. Fixed with an
  IVF_HNSW_SQ index and by not selecting vectors.

## 13:27 to 14:46: making the sample queries answerable

- 13:34: a pilot design for rewriting the samples (a reasoning model per query, a 20k-token corpus
  profile, LLM verification). 13:55: projected $50 to $60 for all 437.
- 14:02: Jarrah: "it really shouldn't cost this much". The run was stopped at 45 queries, about $11
  total spent.
- The redesign moved structured checks into code and batched a cheap model 10 queries per call.
  14:46: all 437 for $0.71; a fix round for replacements brought the final run to $0.78. PR 22.

## 13:50 to 14:15: labelling pilots and a rejected fix

- Labelling pilot 1 ($1.67): the best screener kept only 65% of true answers.
- 13:57: the debug UI and `?debug=true` trace (PR 17).
- 14:02: "experienced devs from ai companies" failed. "ai" matched as a substring of industry
  labels (8,673 of 26,844 employers), and the corpus records most staff and principal engineers as
  "Senior". PR 18 fixed it with a word-boundary rule and prompt rules.
- 14:13: Jarrah rejected PR 18 as bespoke heuristics and asked for something "more horizontal, more
  generalised, more SMART, more zero-shot". This set the direction for the rest of the day.
- 14:15: PR 19, counted ranking ("hire the most from Meta" returns OpenAI 5, DoorDash 3, ...), with
  countability derived from the schema.

## 14:23 to 15:08: zero-shot query understanding

- 14:23: Jarrah approved the zero-shot plan, implemented by parallel workers. 14:32: draft PR 20
  with 60 tests: data-built tag vocabularies and field stats, an embedding tag resolver, a prompt
  generated from the schema, the verifier, and the rule parser and hand vocabulary deleted.
- 14:28: Jarrah asked for a comparison of rerank models (PR 21, 12 models on OpenRouter).
- 14:36: labelling pilot 2. DeepSeek V4.1 Flash had 98.9% screener recall but a projected $900.
- 14:44: the backend ablation on the Mac. Graph alone 0.45, best without graph 0.27, graph plus
  vector 0.54 (same as all three). 32 to 44% of sample queries came back empty with the graph on.
  Cold p50 810 ms, p95 1.08 s.
- 14:51: the P@10 ceiling (0.70) was found and P@min(K, n) added. The ablation grouped precision
  losses into four classes (see [evaluation.md](evaluation.md)).
- 15:03: value-linking probe: OpenAI embeddings 0.59/0.79/0.80, local bge 0.55/0.79/0.73, BM25
  0.35/0.25/0.11 (industry/department/level).
- 15:08: arms on 122 weak queries: main 0.471, zero-shot 0.417, zero-shot plus verifier 0.525,
  local hints 0.405 and 0.510. Follow-up fixes: role nouns target people, level words become
  seniority sets, closed values are soft unless named, roles default to current, verifier on.
  PR 23 (alternate names) merged.

## 15:22 to 16:25: held-out discipline, latency, tags, core cleanup

- 15:22: the process rule: diagnose on train, report held-out. Round 4 held-out: main 0.452, the
  zero-shot branch with verifier 0.509.
- Round 5: tag threshold 0.7. Held-out 0.555 with verifier, 0.488 without, on warm caches. Cold,
  9% of parses missed the deadline, the gain disappeared (0.488), p95 was 1,233 ms, and the verifier
  was skipped on 72 of 122 queries. The cold number is the one that counts.
- 15:25: labelling cost table: $125 for synthetic, about $580 for all sets.
- 15:43: Jarrah set the latency target: uncached p90 under 1 s with rerank on.
- 15:48: Jarrah capped labelling at $50. A DeepSeek provider route charging about 10 times list
  price was found and fixed.
- Tag work: compound concepts split into one phrase each (coverage 0.68 to 0.75); two prompt
  examples that leaked into eval sets replaced; soft tags tried and dropped (won on train, lost on
  held-out 0.544 vs 0.561).
- Round 8, cold latency arms. Embedding the raw query for vector search gave p90 971 ms and P@min
  0.514; speculative text search, vocabulary hints, provider pinning and a smaller model did not
  help. Spend $4.53.
- Co-occurrence sibling tags: held-out 0.508 to 0.538, R@20 0.300 to 0.327.
- 16:05 PR 20 merged; 16:09 PRs 24 and 22 merged.
- 16:09: Jarrah: `core/` must be fully domain-independent. PR 25 moved the prompt content to
  `domain/people/prompt.toml` and the catalog to `schema.toml`, added a test against domain words in
  the core prompt, and turned siblings on. Merged 16:25.
- 16:14: PR 26, parallel eval harness and free re-scoring. Cloud evals ran 526 queries in 85 s
  (PR 27).
- Recall analysis on train found the 240-hit cap on scoped text search; PR 28 first text-scored
  most graph candidates (later reverted, see below).

## 16:25 to 16:55: evening

- Synthetic v2 labelling finished within the $50 cap: 238 queries (120 exact, 89 LLM-judged, 29
  broad), committed to the `llm-labels` branch. Not yet merged.
- 16:42: PR 29 (cloud eval config) merged. The Mac hit 7 of 8 GB swap, so quality runs moved to the
  cloud and the Mac kept only latency work.
- 16:42: Jarrah asked why `domain/people/graph.py` holds so much domain-specific code, and said it
  should be config, learned at ingest, or inferred by the LLM. A refactor to move it into config
  started (no PR yet).
- 16:43 and 16:45: PRs 31 and 32 merged. Multi-hop held-out P@min went from 0.282 to 0.689. PR 33
  (prelude anchoring, 402 ms to 3 ms on the slowest shape) is open, waiting on a regression run.
- 16:47: PR 21 merged: rerank options and the 12-model comparison.
- PR 28 changed scope. Text-scoring every graph candidate gave no held-out gain and was reverted.
  The PR now fixes the API's memory growth (glibc arenas), tightens sibling tags, and makes
  rerank-2.5 the default with a guaranteed 400 ms. Jarrah chose the guaranteed reranker over a
  strict 1 s p90. Open, waiting on a cold held-out run and a memory curve.

See [future-work.md](future-work.md) for everything pending. Total OpenRouter spend was about $47
at 16:18; the evening's runs added a few dollars.

## What we abandoned

| What | When | Why |
|---|---|---|
| Constraint relaxation | 11:29 | Hid the data mismatch and returned wrong answers |
| Local embedding models at ingest (fastembed, wordllama) | 11:56, 13:20 | 30 GB RAM crash; over 50 minutes on CPU; lower quality |
| Literal title matching for roles (PR 8 approach) | 12:10 | Enumerating titles; "sales leaders at salesforce" returned 1 result |
| Title-regex eval truth | 13:15 | Rewarded agreeing with the regex; label audit found real errors |
| Per-query reasoning-model solvability pass | 14:02 | $50 to $60 projected; code checks and batching did it for $0.78 |
| PR 18 word-boundary and prompt-rule fixes | 14:13 | Hand-written heuristics |
| Rule-based parser and hand vocabularies | 14:32 (PR 20) | Replaced by schema-built prompt and data-built vocabularies |
| Soft tag constraints | about 15:40 | Lost on held-out |
| Speculative text search, local vocabulary hints | about 15:55 | Did not help cold latency or quality |
| Tag frequency cap | about 16:00 | No gain |
| Text-scoring every graph candidate | evening (PR 28) | No held-out gain; +90 ms and +0.6 GB |
| Inline `EXISTS` for nested plans | 16:45 (PR 32) | Re-evaluated per outer row, up to 2 s |

## Pull requests

| PR | Merged | Title |
|---|---|---|
| 1 | 11:21 | Precision/recall@K eval harness and eval sets |
| 2 | 11:33 | Search service v1 |
| 3 | 11:40 | Bound ingest memory (fix 30 GB RAM use) |
| 4 | 11:59 | run.sh, arm64 Docker fix, progress logs, resumable ingest |
| 5 | 12:05 | Collapse duplicate profiles by LinkedIn URL |
| 7 | 12:06 | Cut embedding round trips from similar-company queries |
| 6 | 13:11 | Evals: map duplicate person ids to the canonical profile |
| 8 | 13:12 | LLM parser: role categories use function and seniority |
| 9 | 13:13 | Per-request backend switch and backend ablation eval |
| 11 | 13:35 | Company queries through their people |
| 12 | 13:35 | Embed the likely text query while the parse runs |
| 14 | 13:39 | Explain strict filters on sparse fields |
| 13 | 13:41 | OpenAI embeddings only |
| 15 | 13:50 | Semantic roles; role eval set; embedding cache OOM fix |
| 16 | 13:52 | Persist query embeddings and LLM replies |
| 17 | 14:08 | Debug UI and search trace |
| 19 | 14:44 | Rank companies by count of matching people |
| 23 | 15:08 | Alternate company names |
| 20 | 16:05 | Zero-shot query understanding and verifier |
| 24 | 16:09 | Uncached p90 under 1 s |
| 22 | 16:09 | Answerable sample query set |
| 26 | 16:17 | Parallel eval harness, free re-scoring |
| 25 | 16:25 | Core domain-agnostic: prompt and schema as config |
| 27 | 16:26 | Quality evals in a cloud session |
| 29 | 16:42 | Cloud evals config cleanup |
| 31 | 16:43 | Multi-hop: nested where plans and eval set |
| 32 | 16:45 | Multi-hop: nested plans as CALL preludes |
| 21 | 16:47 | Rerank options and model comparison |
| 10 | closed | Superseded by 15 |
| 18 | closed | Rejected: hand-written heuristics |
| 28 | open | Memory fix, rerank-2.5 with guaranteed 400 ms, tighter siblings |
| 30 | open | This documentation |
| 33 | open | Multi-hop preludes start from named entities |
