"""Plain-text cards a reranker reads for each candidate: structured facts from the graph plus free text.

The graph card (``PeopleGraph.cards``) lists jobs, schools, size and age; the free text adds what only
the documents say: a person's own summary, a company's description. Without it a reranker cannot
tell an AI company from any other "Software Development" company.
"""

from __future__ import annotations

from typing import Sequence

from peoplesearch.core.interfaces import TextStore

from .catalog import ENTITIES, PERSON
from .graph import PeopleGraph

# Longest free-text excerpt added to a card, in characters (about 100 tokens).
ABOUT_CHARS = 400


def _about(target: str, chunks) -> dict[str, str]:
    """entity id -> its descriptive text: a person's profile chunk, a company's (single) document."""
    about: dict[str, str] = {}
    for chunk in chunks:
        if target == PERSON and chunk.meta.get("kind") != "profile":
            continue  # job chunks repeat what the graph card already lists
        about.setdefault(chunk.entity_id, chunk.text)
    return about


class CardRenderer:
    def __init__(self, graph: PeopleGraph, text: TextStore):
        self.graph = graph
        self.text = text

    def __call__(self, target: str, ids: Sequence[str]) -> dict[str, str]:
        cards = self.graph.cards(target, ids)
        about = _about(target, self.text.fetch(ENTITIES[target].collection, list(ids)))
        return {i: f"{card}\nAbout: {about[i][:ABOUT_CHARS]}" if about.get(i) else card for i, card in cards.items()}
