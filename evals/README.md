# Search evals

This folder measures precision and recall @K for the people/company search service. It only talks to the service over HTTP (`GET /search?q=&k=`), so it doesn't depend on how the pipeline works inside.

Run everything from this directory. It needs Python 3.10+ and uses only the standard library. The judge additionally needs an OpenRouter or OpenAI key.

## What gets graded

- **A result is one entity ID.** For a people query that's a person ID (`cs_member_id`). For a company query it's a company ID (`cs_company_id`). If a result has the wrong type for the query, it still takes up a slot in the ranking but can never count as relevant.
- **Relevance is binary.** A result is relevant if its record in the corpus meets every hard constraint in the query. We grade against the data, not the real world, so information missing from the record counts as "not met".
- **Duplicate profiles count once.** 94 person IDs are duplicates of another profile with the same LinkedIn URL. As in the service's ingest, the first ID in file order is canonical. `sets/person_aliases.json` maps each duplicate to its canonical ID. The scorer applies it to returned IDs, and a repeat of the same person takes up a slot but can't count as relevant twice.
- **Evidence is logged but not scored.** The judge records which fields satisfied each criterion, so you can audit its decisions.

## Eval sets (`sets/`)

| file | queries | truth | what it's for |
|---|---|---|---|
| `synthetic.jsonl` | 279 (188 people, 91 company) | exact, computed from structured fields | true recall; slices by routing path |
| `sample_people.jsonl` | 190 | LLM-judged, pooled | the supplied people queries |
| `sample_companies.jsonl` | 247 | LLM-judged, pooled | the supplied company queries |

Each synthetic query has a `category`, which says which routing path it should exercise:

- `graph`: the answer comes from employer or school relationships alone, e.g. "former Intuit employees now at Databricks".
- `text`: the answer comes from titles, industry or keywords alone, e.g. "senior machine learning engineers".
- `hybrid`: the query needs a relationship constraint and a text constraint together, e.g. "product managers who went to UC Berkeley".
- `no_answer`: nothing in the corpus can match, because everyone is in San Francisco. These are scored as "correctly empty" (no non-partial results) instead of P/R.

Synthetic truth is only as good as the role-family regexes in `generate_synthetic.py`. For example, a "Head of Product Design" may or may not be a "product manager". Treat a gap of a few points between systems as noise.

Most sample queries are probably out of corpus (other cities, revenue or enforcement criteria the data doesn't hold). With closed-world grading, many of them will end up with zero relevant results. That is a real finding, not a bug.

## Metrics

- **P@K**: relevant results in the top K, divided by K. If the service returns fewer than K results, we still divide by K.
- **R@K**: relevant results in the top K, divided by all relevant results. This is exact for synthetic queries. For sample queries it's relative to every relevant result any run has surfaced so far.
- **cappedR@K**: relevant results in the top K, divided by min(K, all relevant). A score of 1.0 means "as good as possible at this K".
- **judged@K** (sample sets only): the share of the top K that has a label. Precision ignores unjudged results, so if this is low, run the judge.
- The runner also reports latency p50 and p95, and how many queries took over 1s.

## Workflow

```bash
D=/path/to/extracted/5k_connected   # people_sf_5k.jsonl, companies_sf_5k.jsonl
Q=/path/to/sample/queries           # queries_people.jsonl etc.

# 1. (re)build the sets. This is deterministic, with seed 7.
python generate_synthetic.py --people $D/people_sf_5k.jsonl --companies $D/companies_sf_5k.jsonl
python prepare_samples.py --entity-type person  --inputs $Q/queries_people.jsonl $Q/queries_people_2.jsonl --out sets/sample_people.jsonl
python prepare_samples.py --entity-type company --inputs $Q/queries_companies.jsonl $Q/queries_companies_2.jsonl --out sets/sample_companies.jsonl

# 2. run the service and the baseline
python run_eval.py --sets sets/*.jsonl --endpoint http://localhost:8000/search --name pipeline-v1
python run_eval.py --sets sets/*.jsonl --bm25 $D/people_sf_5k.jsonl $D/companies_sf_5k.jsonl --name bm25

# 3. label the pooled sample results that have no label yet (incremental), then re-score
python judge.py --sets sets/sample_*.jsonl --runs runs/*.jsonl --people $D/people_sf_5k.jsonl \
    --companies $D/companies_sf_5k.jsonl --key-file /Users/work_trial/query_router/open_router_key
python run_eval.py --sets sets/sample_*.jsonl --endpoint http://localhost:8000/search --name pipeline-v1
```

Useful flags for `run_eval.py`:

- `--by template` gives a finer breakdown.
- `--by entity_type` splits people from companies.
- `--drop-partial` scores only results the service didn't flag as relaxed.
- `--send-type` passes `&type=person|company` so you can test retrieval with entity detection taken out of the picture.

## Backend ablation

`ablation.py` runs every set once per combination of retrieval backends (vector, lexical, graph: 7 combinations), using the service's `&backends=` parameter, and reports latency p50/p95, P@K and R@K per query group (each synthetic entity type × category, and each sample set) to `runs/ablation.md` and `runs/ablation.summary.json`. Each combination's run file (`runs/ablation-<combo>.jsonl`) can be pooled by `judge.py`, after which `ablation.py --rescore` re-scores without querying again.

On the Mac, with only Docker, `./scripts/ablation.sh` (from the repo root) does all of it; add `--judge` to label the sample queries with the LLM judge and re-score.

Labels live in `qrels/judgments.jsonl`, one line per (query, result). Derived rubrics live in `qrels/criteria.jsonl`. Both files are append-only and the latest line wins, so you can hand-correct a label by appending a line.
