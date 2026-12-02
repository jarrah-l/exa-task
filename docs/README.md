# Documentation

A natural-language search service over a corpus of 5,000 people and 5,000 companies, built on
2026-12-01. These documents describe how it works, why it is built this way, how it was measured,
and what is left.

| Document | Contents |
|---|---|
| [architecture.md](architecture.md) | Components, life of a query, ingestion, latency budget, code layout. Includes diagrams. |
| [design-decisions.md](design-decisions.md) | The main decisions, the alternatives, and the evidence for each. |
| [core-vs-domain.md](core-vs-domain.md) | How the generic search engine is separated from people/company specifics, and where that is still imperfect. |
| [evaluation.md](evaluation.md) | Metrics, eval sets and how they changed, labelling, error analysis, and which numbers drove which decisions. |
| [future-work.md](future-work.md) | Work in flight at the end of the day, and next steps. |
| [data-notes.md](data-notes.md) | Problems with the supplied corpus and queries. |
| [../evals/report/](../evals/report/) | The eval report: P/R@K against latency per held-out set, with loss cases. |

Related: the top-level [README](../README.md) (running the service, parameters, configuration) and
[evals/README.md](../evals/README.md) (running the evals).

## Summary

- **Shape.** An LLM turns the query into a typed plan of constraints. Structured constraints run
  as Cypher in Neo4j and produce candidates; hybrid text search in LanceDB ranks within them;
  reciprocal-rank fusion combines the two; a reranker rescores the top 30 within a 1 s budget.
- **No hand-written query rules.** The parser prompt is generated from a schema file and the data.
  Concepts such as "ai companies" are linked to corpus values by embedding similarity, not keyword
  lists. `core/` contains nothing specific to people or companies.
- **Strict filters.** Required constraints are never relaxed. The corpus is all San Francisco, so
  queries about other places return empty with a note.
- **Measured on held-out data.** Every eval set has a frozen 30/70 train/held-out split. Truth for
  semantic queries is LLM-judged per record.
- **Current numbers (held-out, from the scorecard).** Single-hop: P@10 0.529, R@10 0.555,
  P@min(10, n) 0.727, against BM25 0.276 / 0.343. Multi-hop: capped R@10 0.70 (BM25 about 0.02),
  graph-step p90 about 25 ms. Uncached latency with the reranker: p50 832 ms, p90 984 ms.

## Glossary

- **Held-out:** queries never looked at while tuning. Each eval set is split once, 30% train and 70%
  held-out; failure analysis uses train only and reported numbers come from held-out. Nothing is
  trained: "train" only means the queries we were allowed to inspect.
- **P@K / R@K:** precision and recall in the top K results.
- **P@min(K, n):** precision over the top min(K, n), where n is the number of true answers, so
  queries with few answers are not penalised.
- **Cold / uncached:** with the embedding and parse caches cleared.
- **Verifier / reranker:** a cross-encoder that rescores the top 30 candidates against the query.

## Keeping these documents current

Numbers are dated by the eval round that produced them. When a result changes, update the entry
in `design-decisions.md` or `evaluation.md` rather than adding a new one, and move finished items
out of the "In flight" section of `future-work.md`. Diagrams are Mermaid, so they render on GitHub
and are edited as text.
