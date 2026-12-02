"""Entity types and field catalog of the people + companies domain, loaded from ``schema.toml``.

The names below are the schema's own (entity types, text collections, scopes), exposed for this
domain's code (graph compiler, ingest, fallback parser) that has to refer to them.
"""

from __future__ import annotations

from pathlib import Path

from peoplesearch.core.schema_config import Schema

SCHEMA = Schema.load(Path(__file__).with_name("schema.toml"))
ENTITIES = SCHEMA.entities
CATALOG = SCHEMA.catalog
DEFAULT_TARGET = SCHEMA.default_target

PERSON, COMPANY = "person", "company"
PERSON_COLLECTION, COMPANY_COLLECTION = ENTITIES[PERSON].collection, ENTITIES[COMPANY].collection
JOB, EDU, STAFF = "job", "education", "staff"
