"""Choosing the result entity type without the LLM, for plans made by the fallback parser.

The query's embedding is compared with an embedding of each entity type's own description (the one
the LLM prompt uses), and the closest type wins. No cue words: the descriptions come from the domain.
The query embedding is normally already cached, because the pipeline starts embedding the query for
text search as soon as the request arrives, so this costs a dot product.
"""

from __future__ import annotations

from typing import Callable, Mapping, Sequence

import numpy as np

from . import trace

EmbedQueries = Callable[[Sequence[str]], np.ndarray]


class TargetChooser:
    def __init__(self, descriptions: Mapping[str, str], embed: EmbedQueries):
        self.names = list(descriptions)
        self.texts = [f"{name}: {text}" for name, text in descriptions.items()]
        self.embed = embed

    def choose(self, query: str) -> str | None:
        """The entity type whose description is nearest the query; None with fewer than two types."""
        if len(self.names) < 2:
            return None
        vectors = np.asarray(self.embed([query, *self.texts]), dtype=np.float32)
        vectors = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
        sims = vectors[1:] @ vectors[0]
        best = self.names[int(np.argmax(sims))]
        trace.record("parse.target", chosen=best, similarity={n: round(float(s), 4) for n, s in zip(self.names, sims)})
        return best
