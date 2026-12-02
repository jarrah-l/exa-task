# Core and domain

The search engine is split so that the pipeline knows nothing about people or companies. Everything
specific to this corpus is in `domain/people/`, and as much of that as possible is data (TOML and
build artifacts derived from the corpus) rather than code. This document describes the boundary, why
it is there, how it is enforced, and where it is still imperfect.

## The rule

`src/peoplesearch/core/` must be usable for any semi-structured corpus with entities, related
records and text. It may not contain:

- names of entity types, fields or values from this corpus,
- prompt wording that refers to the domain,
- keyword lists, title patterns, synonym tables, or per-query rules.

All of those live in `domain/people/`, and where possible as configuration rather than code. General
facts that a model cannot know (a recent rename, a local nickname) are allowed as data in
`synonyms.json`. Learning from the corpus is preferred to writing anything by hand.

Jarrah set this as a principle at 16:09 on 2026-12-01, after the "experienced devs from ai companies"
fix (PR 18) showed how quickly hand-written patches accumulate. PR 25 completed the move.

## What lives where

```mermaid
flowchart LR
    subgraph D [domain/people]
        direction TB
        dd[Data<br/>schema.toml, prompt.toml,<br/>synonyms.json]
        dc[Code<br/>graph.py Cypher compiler, ingest/,<br/>gazetteer, fallback parser]
    end
    subgraph B [ingest artifacts]
        bi[tag vocabularies + embeddings,<br/>co-occurrence siblings,<br/>field stats, coverage, gazetteer]
    end
    subgraph C [core: generic]
        direction TB
        cl[Loaders and catalog<br/>FieldKind, FieldSpec]
        ci[Protocols<br/>GraphStore, TextStore, QueryParser]
        cp[Parsing, resolution, routing,<br/>executor, ranking, verify]
    end
    dd -->|loaded by| cl
    dc -->|ingest writes| bi
    bi -->|read at startup| cp
    dc -.->|implements| ci
    cl --> cp
    ci --> cp
```

| Concern | Core (generic) | Domain (people/companies) |
|---|---|---|
| Entity types | `EntitySpec`: a name, a description for the prompt, a text collection, optional temporal filters | `[entities.person]`, `[entities.company]` in `schema.toml` |
| Fields | `FieldSpec` with a `kind` (entity, closed, tags, number, text, place, exemplar), a backend, allowed ops, a scope | The 23 fields in `schema.toml`: employer, seniority, employer_industry, headcount, staff_past_employer, and so on |
| Parser prompt | Generic instruction per field kind, generic rules, rendering of fields, closed values and numeric spreads | `prompt.toml`: guidance paragraph, per-kind examples, worked query/plan pairs |
| Value linking | `TagResolver`: embed a phrase, keep vocabulary values above `tau`, add co-occurrence siblings | Which fields are tags and which corpus columns feed their vocabulary |
| Relations and counting | Scopes (constraints that must hold on the same related record) and counted constraints, derived from the schema | Scope names "job", "education", "staff"; the Cypher for each field |
| Stores | `GraphStore`, `TextStore`, `QueryParser`, `Resolver` protocols | Neo4j schema and Cypher compiler, LanceDB collections and chunking |
| Fallback | The race against the LLM, the deadline | Gazetteer-based parser that spots corpus company and school names |

## How the prompt is assembled

The LLM prompt is rendered at startup from three sources:

1. The catalog: every field the target type supports, grouped by kind, with its description.
2. The data: the full list of values for each closed field, and percentiles for numeric fields from
   `field_stats.json`, so the model sees what "large" means in this corpus.
3. `prompt.toml`: a short guidance paragraph, one example per kind, and a few worked examples.

The generic part says, for example, that a tags field takes "the concept in plain words, one phrase
per concept". The domain part supplies the example: "'ai startups' gives 'artificial intelligence'".

The worked examples are checked against the eval sets. Two leaked during the day: "fintech and
financial services" and a "companies like PitchBook" exemplar, both of which appear in eval queries.
They were replaced with examples that appear in none ("toys and games" is the current one).

## How the boundary is enforced

- `tests/test_parsing_and_routing.py::test_core_prompt_text_names_no_domain_words` fails if the core
  prompt text contains words such as "company", "person", "employer", "school", "title", "seniority",
  "founder", "job" or "role".
- A case-insensitive search for "compan", "person" or "employer" in `src/peoplesearch/core/*.py`
  currently returns nothing.
- `app.py` is the composition root and the only place concrete implementations are chosen. Core
  modules depend on protocols in `core/interfaces.py`, not on Neo4j or LanceDB.
- `Schema.load` rejects fields that target unknown entity types.

## Adding a field or a corpus

To add a filterable attribute to this corpus: add a `[[fields]]` entry with its `kind` to
`domain/people/schema.toml`, and a condition for it in `CONDITIONS` in `domain/people/graph.py` if
the graph evaluates it. The prompt, routing and resolution pick it up from the catalog. After the
graph-config refactor lands, the Cypher condition will also be a config entry.

To support a different corpus, write a new package beside `domain/people/` with its own schema,
prompt file, graph compiler and ingest, and wire it in `app.py`. This has not been tried. The main
risk is that the Cypher compiler and the ingest are still hand-written per domain, which is the
largest piece of domain code (`graph.py` is about 500 lines). The refactor described below is
meant to remove that.

## Where the boundary is still imperfect

- `graph.py` maps each field to a Cypher fragment by hand. **In progress (no PR yet):** Jarrah asked
  why this code exists at all, and a refactor is moving it out. Node and edge types, how each field
  maps onto the graph, current and past job semantics, record-to-property mapping and card layouts
  go into config (`schema.toml` and a new `ingest.toml`), read by one generic Cypher compiler in core.
  `staff_past_employer`, `staff_school` and `founder_school` become config shorthands for nested
  `employee where {...}` plans, so their hand-written multi-hop Cypher goes away. Coverage, value
  stats, vocabularies and name tables are derived at ingest from that mapping. The remaining word
  lists (company suffixes, place aliases, a title-to-seniority fallback that fills about 6% of jobs)
  stay as config data. The goal is a domain folder holding only data files. The refactor will be
  checked by confirming ingest produces identical records, then by held-out and multi-hop evals
  before and after.
- The fallback parser's behaviour (spot company and school names) is domain code. It could be
  expressed as "entity-kind fields with a gazetteer" and moved to core.
- `prompt.toml` guidance includes rules learned from failures, for example that "at X" puts role and
  employer in the same current job. These are domain wording rather than code, but they are still
  hand-written. Keeping this list short, and testing each line against held-out queries, is the
  discipline that replaces keeping it empty.
- RRF weights and the verifier blend are global constants chosen by eval, not learned per domain.
