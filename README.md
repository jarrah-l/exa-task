# peoplesearch

Natural-language search over people and companies, answered by combining a **graph store** (Neo4j:
who worked where, when, in what role; who studied where) with a **hybrid text store** (LanceDB:
dense + BM25 over profiles, job descriptions and company descriptions).

```
GET /search?q=sales leaders at salesforce&k=10
```

## Quick start

```bash
cp /path/to/5k_connected.zip data/     # the zip is read directly; no need to unpack
make up                                # Neo4j + API in Docker; first run ingests (~1 min) and downloads the embedding model
curl -G localhost:8000/search --data-urlencode "q=people that work at google"
```

The OpenRouter key is read from `/Users/work_trial/query_router/open_router_key` (override with
`OPENROUTER_KEY_FILE=...`). It is mounted as a Docker secret and never copied into the image or repo.
Without a key the service runs with rule-based parsing only.

Local dev (API outside Docker, usually faster on a Mac): `make install && make dev`. Tests: `make test`.

### Parameters

| param | meaning |
|---|---|
| `q` | the query |
| `k` | number of results (default 25) |
| `type` | `person` or `company`; inferred from the query if omitted |
| `backends` | comma-separated subset of `vector,lexical,graph` to use (default: all, or `PS_BACKENDS`) |
| `debug` | `true` adds a `trace` of every intermediate step (see below); off by default |

With the graph off, its filters become text hints (numeric ranges and negations are dropped);
with vector and lexical both off, only graph constraints run. `notes` says what was degraded.
`./scripts/ablation.sh` runs the evals for every combination (see `evals/README.md`).

The response contains `results` (each with `id`, `type`, `score`, `display`, `evidence`,
`score_breakdown`) plus the parsed `plan`, the `route` taken, `notes`, and `timings_ms`.

### Debugging UI

Open <http://localhost:8000/> for a single-page UI over `/search?debug=true`. It shows the rule and
LLM parsers' plans side by side, the resolved plan, routing, expansions, the Cypher sent to Neo4j,
each retrieval list before fusion (graph, vector, lexical and LanceDB's hybrid RRF), the fused
ranking with its score breakdown and source ranks, and the final results with evidence. Hovering a
row highlights that entity in every list. The query and settings live in the URL, so a view can be
shared or reloaded.

The trace is a list of `{stage, at_ms, ...}` events (`parse.rules`, `parse.llm`, `resolve`, `route`,
`expand`, `graph.cypher`, `graph`, `text`, `fuse`, `names`) recorded through `core/trace.py`.
Recording is a no-op unless `debug=true`. In debug mode each hybrid text search is re-run as
vector-only and lexical-only to expose both halves; that extra time is reported as `debug_extra_ms`.

## How a query flows

```
query ─► parse ─► resolve ─► route ─► execute ───────────────────────────► rank ─► results + evidence
        rules ║ LLM   names→ids   per-field     expand (text search for look-alikes)
        (race,         (gazetteer) backend      → graph filter (strict)
         deadline)                              → text search within graph candidates
```

1. **Parse** (`core/parsing.py`, `domain/people/rule_parser.py`). A rule parser and an LLM parser
   run concurrently. The LLM plan is used if it arrives within `PS_LLM_DEADLINE_MS` (650 ms),
   otherwise the rule plan is. Late LLM answers still fill a cache.
2. **Plan** (`core/plan.py`). A list of typed constraints (`field op value`, temporal, hard/soft,
   negated) plus a residual `text_query`. This is the system's central data structure.
3. **Route** (`core/routing.py`). The domain's field catalog says which backend owns each field, so
   routing is a pure function: `graph`, `text`, `graph→text`, `expand→graph→text`, ...
4. **Execute** (`core/executor.py`). Expansions ("companies like PitchBook") search the company
   collection, then become employer filters. Graph constraints produce the candidate set; the text
   query ranks within it. Entities are joined on the shared id.
5. **Rank** (`core/ranking.py`). Reciprocal-rank fusion of graph order, text order and soft-constraint
   matches. Each result carries graph facts and text snippets as evidence, ready for a later
   answer-synthesis step.

## Layout

```
src/peoplesearch/
  core/            generic pipeline: plan, catalog, routing, executor, ranking, parsing (no corpus knowledge)
  infra/           LanceDB hybrid store, Neo4j client, embedders
  domain/people/   everything specific to this corpus: catalog, vocab, normalisation,
                   graph schema + Cypher compiler, gazetteer, rule parser, LLM prompt examples, ingest
  api/             FastAPI app
  app.py           composition root (the only place concrete implementations are chosen)
```

To add a filterable attribute: add a `FieldSpec` to `domain/people/catalog.py` and a condition to
`CONDITIONS` in `domain/people/graph.py`. The LLM prompt picks it up from the catalog automatically.

## Configuration

Environment variables (prefix `PS_`, see `config.py`): `PS_EMBED_MODEL`
(default `openai/text-embedding-3-small` through OpenRouter, with the same key as the LLM parser),
`PS_EMBED_BASE_URL` / `PS_EMBED_API_KEY_FILE` (for example to use api.openai.com with an OpenAI key), `PS_LLM_MODEL`, `PS_LLM_PROVIDERS` (OpenRouter provider order,
default `Cerebras,Groq`), `PS_LLM_DEADLINE_MS`, `PS_BACKENDS` (default `all`), `PS_NEO4J_URI`, ...
