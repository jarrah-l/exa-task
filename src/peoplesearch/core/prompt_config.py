"""Loads a domain's parser prompt content from a TOML file, so none of it lives in code.

Format (all keys optional):

    guidance = "free text appended after the generic rules"

    [kind_notes]            # appended to the generic instruction for a field kind
    tags = "..."

    [[examples]]            # worked examples: a query and its plan as JSON
    query = "..."
    plan = '{"target": ..., "constraints": [...]}'
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PromptConfig:
    guidance: str = ""
    kind_notes: dict[str, str] = field(default_factory=dict)
    examples: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path) -> "PromptConfig":
        data = tomllib.loads(path.read_text())
        return cls(
            guidance=data.get("guidance", "").strip(),
            kind_notes={str(k): str(v) for k, v in data.get("kind_notes", {}).items()},
            examples=[(e["query"], json.loads(e["plan"])) for e in data.get("examples", [])],
        )
