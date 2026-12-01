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


def company_tag_counts(corpus: Corpus) -> Counter:
    """Tag -> number of companies (in-corpus and stub employers) carrying it."""
    return Counter(tag for c in corpus.companies.values() for tag in c["tags"])


SOURCES: dict[str, Callable[[Corpus], Counter]] = {"company_tags": company_tag_counts}


def build_all(corpus: Corpus, catalog: FieldCatalog, embedder: TextEmbedder, index_dir: Path) -> dict[str, int]:
    """Write every vocabulary the catalog asks for under ``<index_dir>/vocab``; returns name -> size."""
    names = sorted({f.vocab for f in catalog if f.kind is FieldKind.TAGS and f.vocab})
    return {name: write_vocabulary(name, SOURCES[name](corpus), embedder, index_dir / VOCAB_DIR) for name in names}
