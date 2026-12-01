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

With the graph off, its filters become text hints (numeric ranges and negations are dropped);
with vector and lexical both off, only graph constraints run. `notes` says what was degraded.
`./scripts/ablation.sh` runs the evals for every combination (see `evals/README.md`).

The response contains `results` (each with `id`, `type`, `score`, `display`, `evidence`,
`score_breakdown`) plus the parsed `plan`, the `route` taken, `notes`, and `timings_ms`.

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

Environment variables (prefix `PS_`, see `config.py`): `PS_EMBEDDER` (`openai` default:
`text-embedding-3-small` through OpenRouter with the same key as the LLM parser; `fastembed` for a
local CPU model, then set `PS_EMBED_MODEL=BAAI/bge-small-en-v1.5`; `wordllama` offline),
`PS_EMBED_BASE_URL` / `PS_EMBED_API_KEY_FILE` (for example to use api.openai.com with an OpenAI key), `PS_LLM_MODEL`, `PS_LLM_PROVIDERS` (OpenRouter provider order,
default `Cerebras,Groq`), `PS_LLM_DEADLINE_MS`, `PS_BACKENDS` (default `all`), `PS_NEO4J_URI`, ...
