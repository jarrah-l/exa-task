"""Which value vocabularies the people domain builds at ingest, and where their values come from.

The catalog says which fields need one (``FieldKind.TAGS`` with a ``vocab`` name); this module says how
to count the values for each name. The generic embed-and-write step is ``core.vocab_build``.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Callable

from peoplesearch.core.catalog import FieldCatalog, FieldKind
from peoplesearch.core.vocab_build import TextEmbedder, write_vocabulary

from .records import Corpus

VOCAB_DIR = "vocab"


def company_tags(corpus: Corpus) -> list[list[str]]:
    """The tags of every company (in-corpus and stub employers)."""
    return [c["tags"] for c in corpus.companies.values()]


# Vocabulary name -> the value lists of the records carrying it (counts and co-occurrence come from these).
SOURCES: dict[str, Callable[[Corpus], list[list[str]]]] = {"company_tags": company_tags}


def build_all(corpus: Corpus, catalog: FieldCatalog, embedder: TextEmbedder, index_dir: Path) -> dict[str, int]:
    """Write every vocabulary the catalog asks for under ``<index_dir>/vocab``; returns name -> size."""
    names = sorted({f.vocab for f in catalog if f.kind is FieldKind.TAGS and f.vocab})
    sizes = {}
    for name in names:
        carriers = SOURCES[name](corpus)
        counts = Counter(v for vs in carriers for v in vs)
        sizes[name] = write_vocabulary(name, counts, embedder, index_dir / VOCAB_DIR, carriers=carriers)
    return sizes
