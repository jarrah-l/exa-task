"""Ingest-time artifacts: company tags, value vocabularies, field statistics, years_experience."""

import json
from collections import Counter

import numpy as np

from peoplesearch.core.plan import Constraint, Op
from peoplesearch.core.vocab_build import write_vocabulary
from peoplesearch.domain.people import coverage
from peoplesearch.domain.people.catalog import CATALOG
from peoplesearch.domain.people.graph import compile_person_query
from peoplesearch.domain.people.ingest import vocabularies
from peoplesearch.domain.people.ingest.records import (
    Corpus, _company_from_record, _stub_from_position, company_tags)


class FakeEmbedder:
    """Deterministic, un-normalised vectors; records every batch it is asked for."""

    def __init__(self):
        self.batches = []

    def embed(self, texts):
        self.batches.append(list(texts))
        return np.array([[len(t) + 1.0, sum(map(ord, t)) % 7 + 1.0, 3.0] for t in texts])


def test_company_tags_are_folded_deduplicated_and_ordered():
    assert company_tags("Software Development", ["software development", "ai ml", "saas"]) == [
        "software development", "ai ml", "saas"]
    assert company_tags(None, ["x"]) == ["x"]


def test_company_and_stub_records_carry_tags():
    corp = _company_from_record({"company_id": 1, "company_name": "A", "industry": "Insurance",
                                 "categories_and_keywords": ["Health Insurance", "insurance"]})
    assert corp["tags"] == ["insurance", "health insurance"] and corp["categories"] == ["health insurance", "insurance"]
    stub = _stub_from_position("2", {"company_name": "B", "company_industry": "Banking",
                                     "company_categories_and_keywords": ["FinTech", 5]})
    assert stub["tags"] == ["banking", "fintech"]


def _corpus() -> Corpus:
    c = Corpus()
    c.companies = {
        "1": {"key": "1", "in_corpus": True, "tags": ["insurance", "health"], "employees": 100,
              "founded_year": 1990, "total_funding": None, "revenue": None},
        "2": {"key": "2", "in_corpus": False, "tags": ["insurance", "banking"], "employees": 300,
              "founded_year": None, "total_funding": None, "revenue": None},
    }
    c.people = [{"id": "p1", "total_months": 120}, {"id": "p2", "total_months": 24}, {"id": "p3", "total_months": None}]
    c.positions = [{"seniority": "Senior", "function": "Engineering"}, {"seniority": "Senior", "function": None}]
    return c


def test_vocabulary_files_match_in_order_counts_and_norm(tmp_path):
    emb = FakeEmbedder()
    sizes = vocabularies.build_all(_corpus(), CATALOG, emb, tmp_path)
    assert sizes == {"company_tags": 3}
    values = json.loads((tmp_path / "vocab/company_tags.values.json").read_text())
    assert values == [{"value": "banking", "count": 1}, {"value": "health", "count": 1},
                      {"value": "insurance", "count": 2}]
    matrix = np.load(tmp_path / "vocab/company_tags.npy")
    assert matrix.dtype == np.float32 and matrix.shape == (3, 3)
    assert np.allclose(np.linalg.norm(matrix, axis=1), 1.0, atol=1e-6)
    expected = emb.embed(["banking"])[0]
    assert np.allclose(matrix[0], expected / np.linalg.norm(expected))


def test_vocabulary_is_embedded_in_chunks(tmp_path):
    emb = FakeEmbedder()
    counts = Counter({f"v{i:02d}": 1 for i in range(10)})
    assert write_vocabulary("t", counts, emb, tmp_path, chunk=4) == 10
    assert [len(b) for b in emb.batches] == [4, 4, 2]
    assert np.load(tmp_path / "t.npy").shape == (10, 3)


def test_field_stats_shape():
    stats = coverage.field_stats(_corpus())
    assert stats["seniority"] == {"values": {"Senior": 2}}
    assert stats["function"] == {"values": {"Engineering": 1}}
    yrs = stats["years_experience"]
    assert yrs["count"] == 2 and yrs["min"] == 2 and yrs["max"] == 10
    assert set(yrs) == {"count", "min", "max", "p10", "p25", "p50", "p75", "p90"}
    assert stats["employer_size"]["count"] == 2 and "revenue" not in stats


def test_years_experience_is_compiled_in_months():
    cs = [Constraint(field="years_experience", op=Op.RANGE, value=[5, None], required=False)]
    cypher, params, _ = compile_person_query(cs, 10)
    assert "total_months" in cypher and 60 in params.values()
