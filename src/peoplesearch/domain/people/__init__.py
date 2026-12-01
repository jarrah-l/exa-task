"""People + companies domain: wires the corpus-specific pieces into a ``core.domain.Domain``."""

from __future__ import annotations

import json
from pathlib import Path

from peoplesearch.core.domain import Domain
from peoplesearch.core.interfaces import TextStore
from peoplesearch.infra.neo4j_client import Neo4jClient

from . import coverage
from .catalog import CATALOG, ENTITIES, PERSON
from .gazetteer import Gazetteer
from .graph import PeopleGraph
from .prompts import EXAMPLES, GUIDANCE
from .resolver import PeopleResolver
from .fallback_parser import FallbackParser
from .text_filters import scoped_text_filter

GAZETTEER_FILE = "gazetteer.json"
FIELD_STATS_FILE = "field_stats.json"


def load_field_stats(index_dir: Path) -> dict:
    """Per-field value counts / percentiles measured on the data at ingest; empty if not built yet."""
    path = index_dir / FIELD_STATS_FILE
    return json.loads(path.read_text()) if path.exists() else {}


def build_domain(neo4j: Neo4jClient, text: TextStore, index_dir: Path) -> Domain:
    gaz = Gazetteer.load(index_dir / GAZETTEER_FILE)
    return Domain(
        name="people",
        catalog=CATALOG,
        entities=ENTITIES,
        default_target=PERSON,
        graph=PeopleGraph(neo4j),
        text=text,
        rule_parser=FallbackParser(gaz),
        resolver=PeopleResolver(gaz),
        llm_guidance=GUIDANCE,
        llm_examples=EXAMPLES,
        scoped_text_filter=scoped_text_filter,
        field_coverage=coverage.load(index_dir),
        field_stats=load_field_stats(index_dir),
    )
