# Status and future work

This page lists what merged most recently, what is pending (each item says what would close it),
and next steps that nobody has started, roughly in priority order. Update this file as items land: move finished items into
[timeline.md](timeline.md) and [design-decisions.md](design-decisions.md) with their numbers.

## Where things stand

Updated at about 16:55 PT on 2026-12-01.

- Held-out P@min(10, n) is about 0.51 to 0.54 cold with the verifier, against 0.45 for the
  pre-zero-shot stack. Held-out R@10 is about 0.24 to 0.26. **Recall is the weakest part of the
  system.** On the separate multi-hop set, held-out P@min is 0.689 after PRs 31 and 32 (0.282 before).
- Uncached p90 was 971 ms with the verifier on. PR 28 (pending) trades a strict 1 s p90 for a
  verifier that always gets 400 ms, at Jarrah's choice.
- These numbers are scored partly against v1 truth, which the label audit showed has errors. The
  labelled v2 synthetic set (238 queries) exists but nothing has been re-scored against it yet.

## Merged this evening

- **PR 21, rerank options.** Per-request rerank model, depth, weight and card length; a
  per-document score cache; cost reporting; the 12-model comparison. Default model unchanged.
- **PRs 31 and 32, multi-hop.** Nested `where` plans derived from the schema, compiled into one
  Cypher statement. See decision 12 in [design-decisions.md](design-decisions.md).
- **PRs 27 and 29, cloud evals.** Quality runs in a cloud session (about 85 s and $0.25 for 526
  queries). The Mac ran out of memory late in the day (7 of 8 GB swap) with several stacks running,
  so the Mac is now used only for latency.

## Pending

### PR 28: memory fix, reranker default, tighter siblings (open)

- **Memory.** The API grew 25 to 57 MB per distinct query until it ran out of memory. The cause was
  glibc arena fragmentation across about 114 worker threads; `MALLOC_ARENA_MAX=2` fixes it (RSS
  stays between 0.8 and 0.92 GiB over 30 queries, against 1.0 rising to 1.77 GiB and a crash).
  LanceDB caches are also bounded, as insurance.
- **Reranker.** Default `mongodb/rerank-2.5` with a guaranteed 400 ms (`PS_VERIFY_MIN_MS`). Held-out
  R@20 0.355 vs 0.320, half the empty results, rerank p95 about 420 ms.
- **Siblings.** Admitted on the Wilson lower bound of their overlap share.
- **Reverted inside the PR.** Text-scoring every graph candidate: no held-out gain, +90 ms, +0.6 GB.
- **Off by default.** `PS_CONCEPT_TEXT_MODE=vector` (held-out 0.475 vs 0.482).
- **Before merge.** A cold held-out run against `main` (P@min, R@20, p90, verifier timeout rate) and
  a 30-query memory curve on the Mac.

### PR 33: multi-hop preludes start from named entities (open)

Warm graph step for multi-hop shapes drops from 380 to 400 ms to under 20 ms, with the same top
results. Also stops nested plans silently dropping text facts. Waiting on a cloud regression run.

### Graph code into config (in progress, no PR yet)

Moving `domain/people/graph.py` into config read by a generic Cypher compiler, so the domain folder
holds only data files. See [core-vs-domain.md](core-vs-domain.md). To be checked by identical
ingest output and before/after held-out and multi-hop evals.

### Synthetic v2 labels into `main`

The labelled set (238 queries: 120 exact, 89 LLM-judged, 29 broad) is on the `llm-labels` branch.
**Done when** it is merged and the headline numbers are re-scored against it, which is free with
PR 26's cached re-scoring.

### Sample-set labels

The 404 answerable sample queries (PR 22) have no labels. At 15:25 the full-corpus labelling method
was projected at about $580 for all sets, most of it for these, which is far over the $50 cap.
Options: reuse the cheap-model batching and code checks that cut the solvability pass from about
$58 to $0.78; label a stratified subset; or judge only the engines' top results ("judge on demand",
already supported by `run_eval`), which gives precision but not recall.

### A full eval report

One report with P@K and R@K against latency, across every labelled set, with loss cases. Waiting on
v2 labels in `main` and on PR 28.

### What text vector search should embed, and whether lexical stays

With the graph on, adding lexical search changes nothing on held-out (P@min 0.62 with or without).
An experiment compares embedding the plan's text query, the raw query, or a parser-written
description. If lexical still adds nothing, removing it simplifies the text store.

## Next steps

### Quality

1. **Recall.** The 240-hit text cap turned out not to be the main loss (see PR 28). Next: remove the hard "senior" filter's dependence on recorded seniority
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

9. **Headroom under 1 s.** p90 is 971 ms. The largest stages are the parse (375 to 400 ms) and the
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
