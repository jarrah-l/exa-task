# Status and future work

This page lists work in progress (each item says what would close it) and next steps that nobody
has started, roughly in priority order. Update this file as items land: move finished items into
[design-decisions.md](design-decisions.md) with their numbers.

## Where things stand

Numbers match the scorecard in `evals/report/`, held-out queries only.

- Single-hop (129 held-out queries with complete labels): P@10 0.529, R@10 0.555, P@min(10, n)
  0.727, capped R@10 0.773. BM25 keyword baseline: P@10 0.276, R@10 0.343.
- Multi-hop (84 held-out): capped R@10 0.70, against about 0.02 for BM25. Graph step p90 about 25 ms.
- Uncached latency on the MacBook, reranker on: p50 832 ms, p90 984 ms; 2 of 85 queries over 1 s.
- The main losses: company names resolving to the wrong company, role words that rank but do not
  filter, and vague size words ("tiny", "small"), the weakest slice at P@10 0.21.

## In progress

### Domain as data files only (in review)

`domain/people/` becomes `schema.toml`, `ingest.toml`, `names.toml` and `prompt.toml`, read by a
generic Cypher compiler, ingest mapping and name tables in core. Ingest output is identical to `main`,
and graph candidate sets match for 82 of 83 held-out multi-hop plans (the one difference is an
intended fix). See [core-vs-domain.md](core-vs-domain.md).

### Fail fast when the graph is down (in review)

A search with Neo4j stopped waited 57 s on driver retries. A change in review caps that at about 2 s and falls back
to text results with a note. It also adds a full-record view to the debug UI.

### Sample-set labels

The 404 answerable sample queries have no labels. The full-corpus labelling method
was projected at about $580 for all sets, most of it for these, which is far over the $50 cap.
Options: reuse the cheap-model batching and code checks that cut the solvability pass from about
$58 to $0.78; label a stratified subset; or judge only the engines' top results ("judge on demand",
already supported by `run_eval`), which gives precision but not recall.

### What text vector search should embed, and whether lexical stays

With the graph on, adding lexical search changes nothing on held-out (P@min 0.62 with or without).
An experiment compares embedding the plan's text query, the raw query, or a parser-written
description. If lexical still adds nothing, removing it simplifies the text store.

## Next steps

### Quality

1. **Recall.** The 240-hit text cap turned out not to be the main loss (scoring every candidate gave no held-out gain). Next: remove the hard "senior" filter's dependence on recorded seniority
   (most staff and principal engineers are recorded as Senior), improve school-name resolution, and
   measure recall at depth 50 to see how much the verifier can recover if retrieval goes deeper.
2. **Parse-deadline misses.** About 9% of cold queries missed the 650 ms deadline in round 5, and
   the fallback plan is much weaker. Options: a smaller model for a first plan with the large model
   refining it; streaming the plan and starting the graph query on the first complete constraint;
   or a cached plan for near-duplicate queries by embedding similarity.
3. **Sector for people.** A person's record only carries their employer's coarse industry label
   (14% have none). Adding the employer's tags and a short description to person chunks at ingest
   would let "account executives in cybersecurity" match on what the employer does.
4. **Empty results.** 32 to 44% of sample queries came back empty with the graph on. Some of that
   is correct (off-geography queries); the rest is over-strict parsing. Split the empty rate by
   cause, and consider returning "suggested queries" (the nearest satisfiable plan) as an explicit
   field rather than relaxing silently.
5. **Learned fusion weights.** RRF weights, the soft-match bonus and the verifier blend were set by
   hand and checked on held-out. With v2 labels there is enough data to fit them on train.

### Generality

6. **Learned fallbacks.** After the graph-config refactor, the title-to-seniority fallback (about
   6% of jobs) is still a word list. It could be learned from the 94% of jobs that carry a label.
7. **A second corpus.** The real test of the core/domain split is a different dataset. Even a small
   one (for example a product catalogue with vendors) would show what still leaks.
8. **Prompt guidance as tested data.** Each line in `prompt.toml` guidance should have at least one
   train query that fails without it and no held-out regression with it.

### Latency and cost

9. **Headroom under 1 s.** p90 is 984 ms. The largest stages are the parse (375 to 400 ms) and the
   verifier (about 300 ms). A local embedder for query-time lookups (bge-small, about 2 ms against
   about 400 ms) is allowed if evals show the quality cost is small; the value-linking probe
   suggests it is small for departments and levels and larger for industries.
10. **Cost per query.** Currently dominated by the parse and rerank calls. Measure and report it
    alongside latency.

### Product

11. **Answer synthesis (RAG).** Responses already carry the plan and per-result evidence, which is
    what a synthesis step needs to write an answer with citations. Not started.
12. **Geographic broadening.** As an explicit, opt-in step (Berlin to Germany to Europe), reported in
    `notes`, never applied silently.
13. **Freshness.** Ingest is a full rebuild keyed by an input fingerprint. Incremental updates to
    both stores would be needed for a live corpus.
