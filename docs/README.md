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
| [timeline.md](timeline.md) | What happened during the day, including what was tried and abandoned, and every PR. |
| [future-work.md](future-work.md) | Work in flight at the end of the day, and next steps. |
| [data-notes.md](data-notes.md) | Problems with the supplied corpus and queries. |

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
- **Numbers at the end of the day.** Held-out P@min(10, n) about 0.51 to 0.54, against 0.45 before
  the zero-shot work. Held-out R@10 about 0.24 to 0.26. Multi-hop held-out P@min 0.689 (0.282 before
  nested plans). Uncached p90 latency 971 ms with reranking, before PR 28's guaranteed 400 ms for the
  verifier. Recall is the main weakness. These have not yet been re-scored on the v2 labels.

## Keeping these documents current

Numbers are dated by the eval round that produced them. When a result changes, update the entry
in `design-decisions.md` or `evaluation.md` rather than adding a new one, and move finished items
out of the "In flight" section of `future-work.md`. Diagrams are Mermaid, so they render on GitHub
and are edited as text.
