"""The bundled people + companies domain, loaded once for tests, with helpers around its graph compiler."""

from peoplesearch.core.entity_resolver import EntityResolver
from peoplesearch.core.fallback_parser import FallbackParser
from peoplesearch.core.gazetteer import Gazetteer
from peoplesearch.domains import graph_store, load_config, resolver

CONFIG = load_config()
SCHEMA = CONFIG.schema
CATALOG = SCHEMA.catalog
ENTITIES = SCHEMA.entities
PROMPT = CONFIG.prompt
PERSON, COMPANY = "person", "company"
GRAPH = graph_store(CONFIG, None)


def compile_person_query(constraints, limit):
    q = GRAPH.compiler.compile(PERSON, constraints, limit)
    return q.cypher, q.params, q.groups


def compile_company_query(constraints, limit):
    q = GRAPH.compiler.compile(COMPANY, constraints, limit)
    return q.cypher, q.params


def gazetteer(companies=None, schools=None) -> Gazetteer:
    return Gazetteer({"company": companies or {}, "school": schools or {}})


def make_resolver(gaz: Gazetteer) -> EntityResolver:
    return resolver(CONFIG, gaz)


def fallback_parser(gaz: Gazetteer) -> FallbackParser:
    return FallbackParser(make_resolver(gaz), CATALOG, SCHEMA.default_target)
