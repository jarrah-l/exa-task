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
| `verify` | `true`/`false`: rerank the top candidates with the verifier (default `PS_VERIFY_ENABLED`, on) |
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
query ─► parse ─────► resolve ──────────► route ─► execute ─────────────────► verify ─────► results + evidence
        LLM ║ names    names→ids (gazetteer)          expand, graph filter,    reranker over
        (race,         concepts→corpus values          text rank, fuse          the top 50
         deadline)     (nearest neighbour)                                      (deadline, optional)
```

The pipeline holds no hand-written vocabulary. The LLM says what the user means, in their words; the
data says which values exist; how a concept is matched depends only on the field's kind.

1. **Parse** (`core/parsing.py`, `core/fallback_parser.py`). The LLM parser races a fallback
   that only spots company and school names known to the corpus and searches the rest of the query
   semantically. The LLM plan is used if it arrives within `PS_LLM_DEADLINE_MS` (650 ms). Late answers
   still fill a cache. The prompt is generated from the catalog: fields grouped by kind, closed-set
   values and numeric percentiles taken from the data (`field_stats.json`), and a few general rules.
2. **Plan** (`core/plan.py`). A list of typed constraints (`field op value`, temporal, hard/soft,
   negated) plus a residual `text_query`. This is the system's central data structure.
3. **Resolve**. Each field has a kind (`FieldKind` in `core/catalog.py`): entity, closed, tags, text,
   number, place or exemplar.
   - Entity names become graph keys through the gazetteer.
   - Tag fields (company industry and categories) are matched by meaning. The parser describes the
     concept ("artificial intelligence", never just "ai"), and `core/resolution.py` keeps the corpus tag
     values whose embeddings are within `PS_TAG_TAU` cosine of that description. The graph then filters
     on those exact values. The tag vocabulary and its embeddings are built at ingest
     (`<index_dir>/vocab/`).
4. **Route** (`core/routing.py`). The catalog says which backend owns each field, so routing is a pure
   function: `graph`, `text`, `graph→text`, `expand→graph→text`, ...
5. **Execute** (`core/executor.py`).
   - Expansions ("companies like PitchBook") search the company collection, then become employer filters.
   - Graph constraints produce the candidate set, and the text query ranks within it.
   - Entities are joined on the shared id. Reciprocal-rank fusion (`core/ranking.py`) combines graph
     order, text order and soft-constraint matches.
6. **Verify** (`core/verify.py`, on by default; `PS_VERIFY_ENABLED` or `?verify=false` turns it off). A cross-encoder
   reranker on OpenRouter scores each of the top 50 candidates' evidence card against the original
   query. Its score is blended with the fused score. It runs inside a total request budget
   (`PS_TOTAL_DEADLINE_MS`, 1000 ms), and if it runs out of time the fused order stands.

Each result carries graph facts and text snippets as evidence, ready for a later answer-synthesis step.

## Layout

```
src/peoplesearch/
  core/            generic pipeline: plan, catalog, graph model, routing, executor, ranking, parsing, gazetteer,
                   entity resolution, fallback parser, record mapping (no corpus knowledge)
  infra/           LanceDB hybrid store, Neo4j client and generic Cypher compiler, embedders
  domain/people/   data files only, everything specific to this corpus:
                     schema.toml  entity types, fields, graph model (nodes, relationships, scopes, how each
                                  field is tested in the graph) and evidence cards
                     ingest.toml  how raw records become nodes, relationships and text chunks (JMESPath)
                     names.toml   name and place normalisation
                     prompt.toml  parser guidance, per-kind notes, worked examples
  api/             FastAPI app
  app.py           composition root (the only place concrete implementations are chosen)
  domains.py, ingest.py  wiring a domain directory to the stores; PS_DOMAIN_DIR picks another domain
```

To add a filterable attribute: add a `[[fields]]` entry (with its `kind` and `graph` mapping) to
`domain/people/schema.toml`, and the property to `ingest.toml` if it is new. No code changes; the LLM prompt
picks it up from the catalog automatically.

## Configuration

Environment variables (prefix `PS_`, see `config.py`): `PS_EMBED_MODEL`
(default `openai/text-embedding-3-small` through OpenRouter, with the same key as the LLM parser),
`PS_EMBED_BASE_URL` / `PS_EMBED_API_KEY_FILE` (for example to use api.openai.com with an OpenAI key), `PS_LLM_MODEL`, `PS_LLM_PROVIDERS` (OpenRouter provider order,
default `Cerebras,Groq`), `PS_LLM_DEADLINE_MS`, `PS_TAG_TAU` (0.7), `PS_VERIFY_ENABLED`, `PS_VERIFY_MODEL`, `PS_VERIFY_DEPTH`, `PS_VERIFY_WEIGHT`, `PS_TOTAL_DEADLINE_MS` (1000), `PS_TAG_SIBLING_SHARE` (0.5: also admit tags that mostly co-occur with the matched ones), `PS_VECTOR_FROM_QUERY` (on: vector search embeds the raw query while the
LLM parses, rather than the plan's text query after it), `PS_BACKENDS` (default `all`), `PS_NEO4J_URI`, ...

Switches that are off by default while evals decide (see the comments in `config.py`):
`PS_VOCAB_HINTS` / `?hints=true` (show the parser matching vocabulary values), `PS_VALUE_EMBEDDER_DIR`
(in-process model for those hints; vectors built by `peoplesearch vocab-local`, needs the `local-values`
extra), `PS_SPECULATIVE_TEXT` (latency: start text search on the raw query while the LLM parses; did not help
cold), `PS_TAG_MAX_SHARE` (tag frequency cap),
`PS_SOFT_MATCH_WEIGHT`.

### Alternate names

The LLM parser lists well-known former and alternate names itself ("Meta" also searches "Facebook").
For names a model can't know, such as local nicknames, recent renames or house abbreviations, put groups
in `data/synonyms.json` (`PS_SYNONYMS_PATH`). The file is optional. Each group is a list of names, or
an object limited to some fields:

```json
[["Facebook", "Meta"], {"fields": ["school", "staff_school"], "same": ["UC Berkeley", "Cal"]}]
```

A constraint naming one of these also matches the others, for any field, before names are resolved.
