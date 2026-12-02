"""A domain is a directory of data files; this loads them.

    schema.toml   entity types, fields, graph model and evidence cards (``core.schema_config``)
    prompt.toml   parser guidance and worked examples (``core.prompt_config``)
    names.toml    name and place normalisation (``core.names``)
    ingest.toml   how raw files map onto the graph and text collections (``core.ingest.mapping``)
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .cards import Cards
from .names import Names
from .prompt_config import PromptConfig
from .schema_config import Schema


@dataclass(frozen=True)
class DomainConfig:
    name: str
    schema: Schema
    prompt: PromptConfig
    names: Names
    ingest: dict[str, Any]
    cards: Cards

    @classmethod
    def load(cls, directory: Path) -> "DomainConfig":
        schema = Schema.load(directory / "schema.toml")
        prompt = directory / "prompt.toml"
        ingest = directory / "ingest.toml"
        return cls(directory.name, schema, PromptConfig.load(prompt) if prompt.exists() else PromptConfig(),
                   Names.load(directory / "names.toml"),
                   tomllib.loads(ingest.read_text()) if ingest.exists() else {}, Cards.from_config(schema.cards))
