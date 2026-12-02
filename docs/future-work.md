# Status and future work

This page has two parts. "In flight" is work that was running at the end of 2026-12-01; each item
says where it stood and what would close it. "Next steps" is work nobody has started, roughly in
priority order. Update this file as items land: move finished items into
[timeline.md](timeline.md) and [design-decisions.md](design-decisions.md) with their numbers.

## Where things stand

- Held-out P@min(10, n) is about 0.51 to 0.54 cold with the verifier, against 0.45 for the
  pre-zero-shot stack. Held-out R@10 is about 0.24 to 0.26. **Recall is the weakest part of the
  system.**
- Uncached p90 is 971 ms with the verifier on, just under the 1 s target, with little headroom.
- These numbers are scored partly against v1 truth, which the label audit showed has errors. They
  will move when v2 labels land.

## In flight

### Synthetic v2 labels

LLM labelling of the 214 semantic synthetic queries, capped at $50. At 16:24, 117 were done (93
with answer sets, 23 kept as broad, precision-only queries), projected at $33 to $35 in total.
Labels are committed to the `llm-labels` branch as they finish. **Done when** the labelled set is
merged and the headline numbers are re-scored against it (free, with PR 26's re-scoring).

### Sample-set labels

The 404 answerable sample queries (PR 22) have no labels. At 15:25 the current method was projected
at about $580 for all sets, most of it for these, which is far over the $50 cap. Options: reuse the cheap-model batching and code checks that cut the
solvability pass from about $58 to $0.78; label only a stratified subset; or label only the engines'
top results ("judge on demand", already supported by `run_eval`), which gives precision but not
recall.

### Recall inside large candidate sets (PR 28, open)

Text search inside a graph candidate set returns at most 240 hits, while broad queries have 770 to
1,935 candidates, so most candidates are never text-scored. PR 28 scores most of them. Needs a
held-out and latency check before merge.

### Multi-hop queries

None of the existing eval sets had true multi-hop queries (a constraint on a record that is itself
reached through another relation). 120 were generated from 6 templates with code-computed truth and the usual
30/70 split. Baseline held-out precision: 0.270 on the pre-zero-shot stack, 0.227 after PR 20. A
generic fix expresses nested relations as nested `where` plans derived from the schema (`Op.WHERE`,
`FieldSpec.links`), with 86 tests passing. Its train measurement was interrupted when the Mac ran
short of memory, and is moving to the cloud eval environment.

### What text vector search should embed, and whether lexical stays

With the graph on, adding lexical search changes nothing on held-out (P@min 0.62 with or without).
An experiment compares embedding the plan's text query, the raw query, or a parser-written
description, across backend combinations, with the verifier on and off, capped at $2. If lexical
still adds nothing, removing it simplifies the text store and saves a little latency.

### Reranker choice (PR 21, open)

PR 21 adds per-request rerank overrides, a per-document score cache, and a comparison of 12
OpenRouter rerank models. Voyage `rerank-2.5-lite` raised R@10 from 0.39 to 0.45 at about 350 ms and
$0.0002 per query; depth 20 brings it to about 300 ms. Richer evidence cards (adding up to 400
characters of summary) are opt-in through `PS_VERIFY_RICH_CARDS` until they are shown to pay for
their extra latency. **Done when** the best model and depth are chosen on held-out under cold
latency, and the default changes only if both improve.

### Where evals run

Jarrah's Mac ran out of memory late in the day (7 of 8 GB swap) with several worktrees and stacks
running. Quality runs now go to a cloud session (`scripts/cloud_evals.sh`, PR 27, about 85 s and
$0.25 for 526 queries). The Mac is used only for latency, since that is where the service runs.

## Next steps

### Quality

1. **Recall.** After PR 28: remove the hard "senior" filter's dependence on recorded seniority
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

6. **Schema-driven Cypher.** `domain/people/graph.py` maps each field to Cypher by hand (about 500
   lines). Declaring each field's node, relationship and property in `schema.toml` would move most
   of it into data and make a second domain much cheaper.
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
