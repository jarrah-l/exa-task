"""People + companies domain: wires the corpus-specific pieces into a ``core.domain.Domain``."""

from __future__ import annotations

from pathlib import Path

from peoplesearch.core.domain import Domain
from peoplesearch.core.interfaces import TextStore
from peoplesearch.core.vocab import VocabIndex
from peoplesearch.infra.neo4j_client import Neo4jClient

from . import coverage
from .cards import CardRenderer
from .catalog import CATALOG, ENTITIES, PERSON
from .gazetteer import Gazetteer
from .graph import PeopleGraph
from .prompts import EXAMPLES, GUIDANCE
from .resolver import PeopleResolver
from .fallback_parser import FallbackParser
from .text_filters import scoped_text_filter

GAZETTEER_FILE = "gazetteer.json"


def build_domain(neo4j: Neo4jClient, text: TextStore, index_dir: Path, rich_cards: bool = False) -> Domain:
    """``rich_cards``: reranker cards also carry the profile summary / company description (see cards.py)."""
    gaz = Gazetteer.load(index_dir / GAZETTEER_FILE)
    graph = PeopleGraph(neo4j)
    return Domain(
        name="people",
        catalog=CATALOG,
        entities=ENTITIES,
        default_target=PERSON,
        graph=graph,
        text=text,
        fallback_parser=FallbackParser(gaz),
        resolver=PeopleResolver(gaz),
        llm_guidance=GUIDANCE,
        llm_examples=EXAMPLES,
        scoped_text_filter=scoped_text_filter,
        field_coverage=coverage.load(index_dir),
        vocabs={name: VocabIndex.for_index_dir(index_dir, name) for name in sorted(
            {f.vocab for f in CATALOG if f.vocab})},
        field_stats=coverage.load_stats(index_dir),
        cards=CardRenderer(graph, text) if rich_cards else None,
    )
