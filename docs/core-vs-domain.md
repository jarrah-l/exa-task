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
flowchart TB
    subgraph data [domain/people: data]
        schema[schema.toml<br/>entity types, fields,<br/>kind, backend, ops, scope]
        prompt[prompt.toml<br/>guidance, per-kind notes,<br/>worked examples]
        syn[data/synonyms.json<br/>optional alternate names]
        built[index_dir/ built at ingest<br/>tag vocab + embeddings, siblings,<br/>field_stats, coverage, gazetteer]
    end

    subgraph dcode [domain/people: code]
        graph[graph.py<br/>field to Cypher condition]
        ingest[ingest/<br/>record parsing, chunking]
        gaz[gazetteer.py, fallback_parser.py]
        norm[normalize.py, coverage.py]
    end

    subgraph core [core: generic]
        cat[catalog.py<br/>FieldKind, FieldSpec]
        sc[schema_config.py, prompt_config.py<br/>TOML loaders]
        parsing[parsing.py<br/>prompt rendered from catalog]
        res[resolution.py<br/>embedding tag resolver]
        route[routing.py]
        exec[executor.py, ranking.py]
        ver[verify.py]
        cnt[vocab.py, vocab_build.py<br/>value vocabularies, co-occurrence]
    end

    schema --> sc --> cat
    prompt --> sc
    cat --> parsing
    cat --> route
    built --> res
    built --> parsing
    syn --> res
    graph -. implements GraphStore .-> exec
    ingest --> built
    cnt --> built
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
the graph evaluates it. The prompt, routing and resolution pick it up from the catalog.

To support a different corpus, write a new package beside `domain/people/` with its own schema,
prompt file, graph compiler and ingest, and wire it in `app.py`. This has not been tried. The main
risk is that the Cypher compiler and the ingest are still hand-written per domain, which is the
largest piece of domain code (`graph.py` is about 500 lines).

## Where the boundary is still imperfect

- `graph.py` maps each field to a Cypher fragment by hand. A schema-driven compiler (fields declare
  their node, relationship and property) would move most of it into data.
- The fallback parser's behaviour (spot company and school names) is domain code. It could be
  expressed as "entity-kind fields with a gazetteer" and moved to core.
- `prompt.toml` guidance includes rules learned from failures, for example that "at X" puts role and
  employer in the same current job. These are domain wording rather than code, but they are still
  hand-written. Keeping this list short, and testing each line against held-out queries, is the
  discipline that replaces keeping it empty.
- RRF weights and the verifier blend are global constants chosen by eval, not learned per domain.
