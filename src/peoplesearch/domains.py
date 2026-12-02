"""Builds a ``core.domain.Domain`` from a domain directory of data files and the concrete stores.

Every domain is data (see ``core.domain_config``); this wiring is the same for all of them.
"""

from __future__ import annotations

from pathlib import Path

from peoplesearch.core.domain import Domain
from peoplesearch.core.domain_config import DomainConfig
from peoplesearch.core.entity_resolver import EntityResolver
from peoplesearch.core.cards import RichCards
from peoplesearch.core.gazetteer import Gazetteer
from peoplesearch.core.ingest import stats
from peoplesearch.core.interfaces import TextStore
from peoplesearch.core.text_scope import scoped_text_filter
from peoplesearch.core.vocab import VocabIndex
from peoplesearch.infra.neo4j_client import Neo4jClient
from peoplesearch.infra.neo4j_graph import Neo4jGraph

GAZETTEER_FILE = "gazetteer.json"
DEFAULT_DOMAIN = Path(__file__).with_name("domain") / "people"


def load_config(directory: Path | None = None) -> DomainConfig:
    return DomainConfig.load(Path(directory) if directory else DEFAULT_DOMAIN)


def graph_store(config: DomainConfig, neo4j: Neo4jClient | None) -> Neo4jGraph:
    s = config.schema
    return Neo4jGraph(neo4j, s.graph, s.catalog, config.names, config.cards)


def resolver(config: DomainConfig, gazetteer: Gazetteer) -> EntityResolver:
    s = config.schema
    return EntityResolver(gazetteer, s.graph, s.catalog, config.names, s.entities)


def build_domain(neo4j: Neo4jClient | None, text: TextStore | None, index_dir: Path,
                 config: DomainConfig | None = None, gazetteer: Gazetteer | None = None,
                 rich_cards: bool = False) -> Domain:
    """``rich_cards``: reranker cards also carry an excerpt of the entity's own text (see ``core.cards``)."""
    config = config or load_config()
    s = config.schema
    resolve = resolver(config, gazetteer if gazetteer is not None else Gazetteer.load(index_dir / GAZETTEER_FILE))
    graph = graph_store(config, neo4j)
    return Domain(
        name=config.name,
        catalog=s.catalog,
        entities=s.entities,
        default_target=s.default_target,
        graph=graph,
        text=text,
        resolver=resolve,
        llm_guidance=config.prompt.guidance,
        llm_examples=config.prompt.examples,
        llm_kind_notes=config.prompt.kind_notes,
        scoped_text_filter=scoped_text_filter(s.entities, s.graph, s.catalog),
        field_coverage=stats.load_coverage(index_dir),
        vocabs={name: VocabIndex.for_index_dir(index_dir, name) for name in sorted(
            {f.vocab for f in s.catalog if f.vocab})},
        field_stats=stats.load_stats(index_dir),
        cards=RichCards(graph, text, s.entities, config.cards) if rich_cards else None,
    )
