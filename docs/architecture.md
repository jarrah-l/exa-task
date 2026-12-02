# Architecture

This document describes the system as it stands on `main` at the end of 2026-12-01 (after PR 26 and
PR 25). It covers the components, how a query moves through them, how the indexes are built, and the
latency budget. The reasons behind the main choices are in [design-decisions.md](design-decisions.md).

## What the service does

`GET /search?q=<natural language>&k=<n>` returns a ranked list of people or companies from a corpus of
5,000 LinkedIn-style person profiles and 5,000 company records. Each result carries an id, a score, a
display card, the evidence that matched (graph facts and text snippets), and a per-signal score
breakdown. The response also includes the parsed query plan, the route taken, notes about anything
that was degraded or excluded, and per-stage timings. `?debug=true` adds a full trace of intermediate
steps, which the debugging UI at `/` renders.

The target is an uncached p90 under 1 second with the verifier on.

## Components

```mermaid
flowchart TB
    client([Client or debug UI]) -->|GET /search| api[FastAPI app]
    api --> p1

    subgraph core [core pipeline]
        direction LR
        p1[Parse<br/>LLM races fallback] --> p2[Resolve<br/>names, tag concepts] --> p3[Route<br/>graph / text] --> p4[Execute<br/>graph filter, text rank,<br/>RRF fusion] --> p5[Verify<br/>rerank top 30]
    end

    subgraph domain [domain/people]
        direction LR
        schema[schema.toml<br/>entities, fields, kinds] ~~~ prompt[prompt.toml<br/>guidance, examples] ~~~ cypher[graph.py<br/>Cypher compiler] ~~~ gaz[gazetteer,<br/>fallback parser]
    end

    subgraph models [models via OpenRouter]
        direction LR
        llm{{gpt-oss-120b<br/>Cerebras}} ~~~ emb{{text-embedding-3-small}} ~~~ rr{{rerank-3-lite<br/>rerank-2.5 pending}}
    end

    subgraph stores [stores]
        direction LR
        neo[(Neo4j<br/>people, companies,<br/>positions, schools)] ~~~ lance[(LanceDB<br/>vector + BM25)] ~~~ cache[(disk caches<br/>embeddings, parses)]
    end

    domain -.->|configures| core
    p1 --> llm
    p2 --> emb
    p4 --> neo
    p4 --> lance
    p5 --> rr
```

| Component | What it holds or does |
|---|---|
| Neo4j | People, companies (25,936 including stubs for employers with no company record), 48,942 positions, schools. Answers structured constraints: employer, past employer, school, seniority, function, industry tags, size, founding year, funding, and relations such as "companies whose staff used to work at X". |
| LanceDB | Two hybrid (vector plus BM25) collections. `person_chunks` has about 54k rows: one per position plus a profile summary per person. `company_docs` has one document per company. The vector index is IVF_HNSW_SQ. |
| LLM parser | `openai/gpt-oss-120b` on OpenRouter, pinned to Cerebras first and Groq second. Turns the query into a typed `QueryPlan`. Typical latency is 375 to 400 ms. |
| Embedder | `openai/text-embedding-3-small` through OpenRouter, for documents at ingest and queries at search time. |
| Verifier | `mongodb/rerank-3-lite` through OpenRouter's `/rerank` endpoint; PR 28 (pending) switches the default to `mongodb/rerank-2.5`. Scores the top 30 candidates' evidence cards against the raw query. Model, depth, weight and card length can be overridden per request. |
| Disk caches | Query embeddings and LLM parses persist across restarts, so repeated eval runs are cheap. Late parses that miss the deadline are still cached. |

Everything runs in Docker through `run.sh`, which needs nothing else installed. The API container is
capped at 4 GB and Neo4j at 2 GB, after an early ingest used 30 GB and crashed the host.

## Life of a query

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant P as Pipeline
    participant L as LLM parser
    participant F as Fallback parser
    participant E as Embedder
    participant R as Resolver
    participant G as Neo4j
    participant T as LanceDB
    participant V as Verifier

    C->>P: GET /search?q=...
    par parse race (deadline 650 ms)
        P->>L: query + schema-built prompt
        P->>F: query (gazetteer names only)
    and prefetch
        P->>E: embed raw query (vector search input)
    end
    L-->>P: QueryPlan (or deadline: use fallback plan)
    P->>R: synonyms, entity names to ids, tag phrases to corpus tags
    R->>E: embed tag phrases (cached)
    R-->>P: resolved plan
    P->>P: route: which fields go to graph, which to text
    P->>G: hard constraints (Cypher)
    G-->>P: candidate ids, soft-match counts
    P->>T: hybrid text search restricted to candidates
    T-->>P: ranked chunks
    P->>P: RRF fusion (text rank, graph rank, soft bonus)
    P->>V: top 30 cards + query (remaining budget)
    V-->>P: rerank scores, blended 50/50 with fused score
    P-->>C: results, evidence, plan, notes, timings
```

### 1. Parse

The LLM parser and a fallback parser race. The fallback only recognises company and school names
that exist in the corpus (from the gazetteer) and passes the rest of the query to semantic search.
If the LLM plan arrives within `PS_LLM_DEADLINE_MS` (650 ms) it wins; otherwise the fallback plan is
used and the late LLM answer is still written to the parse cache. When the fallback is used, the
target type (person or company) is chosen by embedding similarity between the query and the entity
descriptions.

The prompt is built from the schema at startup: every field grouped by kind, the full list of values
for closed fields, and numeric spreads (percentiles) from `field_stats.json`. Domain wording and
worked examples come from `domain/people/prompt.toml`. There are no hand-written vocabularies or
per-query rules in code.

While the LLM parses, the raw query is embedded. Vector search uses that embedding directly
(`PS_VECTOR_FROM_QUERY`, on by default), so the embedding round trip is off the critical path.

### 2. The query plan

`QueryPlan` is the central data structure (`core/plan.py`):

- `target`: the entity type to return.
- `constraints`: each has a `field`, an `op` (`in`, `match`, `range`, `similar`), a `value`, an
  optional `temporal` (current, past, former), `negate`, and `required` (hard filter or soft boost).
- `text_query`: whatever is left that only semantic search can serve.
- `aggregate` and `limit`, for queries like "which companies hired the most people from Meta".

For "sales leaders at salesforce", the plan is roughly: target person; `employer in [Salesforce]`,
current; `function in [sales]`, current, required; `seniority in [director, vp, cxo, ...]`, soft;
`title match ["sales leader"]` for semantic matching within the same job.

### 3. Resolve

How a constraint is resolved depends only on its field's kind (`FieldKind` in `core/catalog.py`):

| Kind | Examples | Resolution |
|---|---|---|
| `entity` | employer, school, company | Name to graph id through the gazetteer. Alternate names come from the LLM ("Meta" also searches "Facebook") and an optional `synonyms.json`. |
| `closed` | seniority, function | The prompt lists every value; the LLM picks from them. Required only when the query names the value itself. |
| `tags` | company industry and categories | The LLM writes the concept in words. `TagResolver` keeps corpus tag values whose embeddings are within cosine 0.7 of the phrase, plus co-occurring "sibling" tags. Compound concepts are split into one phrase each and unioned. |
| `number` | headcount, founded year, years of experience | Range filter. Vague words ("large", "experienced") become soft ranges. |
| `text` | title, degree | Matched semantically in LanceDB, scoped to the same job as any employer constraint. |
| `place` | location | Strict match. The corpus is all San Francisco, so other places return empty with a note. |

### 4. Route

The catalog records which backend owns each field, so routing is a pure function of the plan:
`graph`, `text`, `graph→text`, `expand→graph→text`, and so on. `?backends=` can switch backends off
for ablations; with the graph off, its filters become text hints and `notes` says so.

### 5. Execute

`core/executor.py` runs in two halves so the verifier can sit between them.

- **Expand.** "Companies like X" runs a text search over company documents, then becomes an employer
  filter.
- **Graph.** Required constraints are compiled to Cypher (`domain/people/graph.py`) and produce the
  candidate set, up to 2,000. Soft constraints only add to a match count. If required constraints
  match nothing, the result is empty with a note. Nothing is relaxed.
- **Nested plans.** A constraint with `op: "where"` carries a plan over a linked entity type
  ("companies founded by former Uber employees"). Structural nested plans compile into the same
  Cypher statement as `CALL` preludes that collect keys, innermost first, and the outer match filters
  on those keys. Nested plans with a text part run as their own search first. See decision 12 in
  [design-decisions.md](design-decisions.md).
- **Text.** Hybrid search in LanceDB, restricted to the graph candidates, with temporal and
  same-job scoping where the plan asks for it.
- **Fuse.** Reciprocal-rank fusion (k=60) over the text rank and the graph rank. The graph rank is
  weighted 0.35 when there is a text query, because order within the candidate set is only a prior.
  Each satisfied soft constraint adds a bonus (`PS_SOFT_MATCH_WEIGHT`, 0.5 in RRF units).
- **Count.** For counted queries ("hired the most from Meta") the ranking is the number of matching
  related records. Which fields can be counted is derived from the schema.

### 6. Verify

The verifier sends the raw query and an evidence card for each of the top 30 fused candidates to
the reranker. Its min-max normalised score is blended 50/50 with the fused score. It only runs if the
remaining request budget (1,000 ms total, minus a safety margin) allows; otherwise the fused order
stands and a note says so. Queries whose plan is fully structured (for example "people who work at
Google") and count-ordered queries skip it. Scores are cached per (model, query, document), so a
deeper rerank only pays for unseen documents.

Pending in PR 28: the verifier always gets at least 400 ms (`PS_VERIFY_MIN_MS`), even if the request
then runs past 1 s, and the default model becomes `mongodb/rerank-2.5`.

### 7. Respond

`finish` cuts to `k`, loads display cards for only those ids, attaches evidence, and returns. Strict
filters on sparsely populated fields (funding is known for 40% of companies, revenue 59%, founding
year 83%) add a note saying how many records were excluded for lacking a value.

## Ingestion

```mermaid
flowchart TB
    zip[(5k_connected.zip<br/>people, companies, edges)] --> load[load_corpus<br/>records.py]
    load --> dedup[Collapse duplicate profiles<br/>by LinkedIn URL<br/>5,000 to 4,906 people]
    dedup --> norm[Normalise<br/>cast strings, trust active-position flag,<br/>key nameless employers by name]

    norm --> graphjob[Graph load, worker thread]
    norm --> textjob[Text index, main thread]

    graphjob --> neo[(Neo4j<br/>Person, Company incl. stubs,<br/>Position, School)]

    textjob --> chunks[person_chunks: one per position + profile summary<br/>company_docs: one per company]
    chunks --> embc[Embedding cache<br/>resumable, saves every 1,024]
    embc -->|8 concurrent x 256 texts| emb{{text-embedding-3-small}}
    embc --> lance[(LanceDB<br/>IVF_HNSW_SQ + FTS)]

    norm --> gaz[Gazetteer<br/>company and school names]
    norm --> cov[Field coverage + field_stats<br/>fill rates, percentiles]
    lance --> vocab[Vocabularies<br/>tag values + embeddings,<br/>co-occurrence siblings]
    vocab --> idx[(index_dir/<br/>vocab, gazetteer.json,<br/>field_stats.json, manifest)]
    gaz --> idx
    cov --> idx
```

Notes on the ingest:

- The graph is built from each profile's `experience` list, not from `person_company_edges.csv`. The
  edge file only links to the 5,000 in-corpus companies and has no titles. `experience` has about
  49,000 positions across about 26,000 employers. Out-of-corpus employers become stub `Company` nodes
  carrying the company snapshot embedded in each position; only in-corpus companies are returned as
  company results.
- Graph load and text indexing run in parallel, since one waits on Neo4j and the other on the
  embedding API.
- The vocabularies (tag values, their embeddings, co-occurrence siblings, closed-field values) are
  built from the data. Nothing in them is hand-written.
- `years_experience` is derived from position dates at ingest.
- A fingerprint of the input files and embedder id decides whether to re-ingest. A full ingest on
  the Mac with a warm embedding cache takes about 6.5 s at 1.5 GB peak; the first run with no cache
  took 134 s.

## Latency budget

These are the numbers from before the evening's changes. They do not yet include PR 28's
guaranteed 400 ms for the verifier, which will raise the tail above 1 s on slow parses.

Measured cold (no cache) on Jarrah's Mac over 122 queries (eval round 8), with the current
defaults:

| Stage | Typical time | Notes |
|---|---|---|
| LLM parse | 375 to 400 ms | Cerebras serves 118 to 122 of 122. The deadline is 650 ms. |
| Raw-query embedding | about 400 ms | Overlaps the parse. |
| Tag resolution | 0 to 400 ms | One embedding call per uncached tag phrase. |
| Graph + text + fuse | 50 to 150 ms | |
| Verify (depth 30) | about 300 ms | Skipped if the budget is spent. |
| **End to end** | **p50 783, p90 971, p95 984 ms** | Verify ran on 112 of 122. |

Warm (cached) queries take 20 to 85 ms without the verifier.

## Code layout

```
src/peoplesearch/
  core/            generic pipeline: plan, catalog, parsing, resolution, routing, executor,
                   ranking, verify, trace. No corpus knowledge.
  domain/people/   schema.toml, prompt.toml, Cypher compiler, gazetteer, fallback parser,
                   normalisation, coverage, ingest.
  infra/           LanceDB store, Neo4j client, embedders, reranker, disk caches.
  api/             FastAPI app and the static debugging UI.
  app.py           composition root: the only place concrete implementations are chosen.
evals/             eval sets, labelling, runner, metrics, ablation, splits.
scripts/           ablation.sh, latency.py, try_queries.py.
```

See [core-vs-domain.md](core-vs-domain.md) for what is allowed in each layer.
