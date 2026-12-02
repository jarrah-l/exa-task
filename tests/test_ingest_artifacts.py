"""Ingest-time artifacts: config-driven record mapping, value vocabularies, field statistics, years_experience."""

import json
from collections import Counter

import numpy as np

from peoplesearch.core.ingest import stats
from peoplesearch.core.ingest.mapping import GraphData, Values, _props
from peoplesearch.core.plan import Constraint, Op
from peoplesearch.core.vocab_build import write_vocabulary
from peoplesearch.ingest import build_vocabularies
from people_domain import CATALOG, CONFIG, SCHEMA, compile_person_query


class FakeEmbedder:
    """Deterministic, un-normalised vectors; records every batch it is asked for."""

    def __init__(self):
        self.batches = []

    def embed(self, texts):
        self.batches.append(list(texts))
        return np.array([[len(t) + 1.0, sum(map(ord, t)) % 7 + 1.0, 3.0] for t in texts])


def _values() -> Values:
    classifiers = {n: [(tuple(r["words"]), r["value"]) for r in c["rules"]]
                   for n, c in CONFIG.ingest["classifiers"].items()}
    return Values(CONFIG.names, classifiers)


def _source(node: str) -> dict:
    return next(s for s in CONFIG.ingest["sources"] if s["node"] == node)


def test_company_records_carry_folded_deduplicated_ordered_tags():
    row = _props(_values(), _source("company")["properties"],
                 {"company_id": "1", "company_name": "Acme, Inc.", "industry": "Insurance",
                  "categories_and_keywords": ["Health Insurance", "insurance"], "is_public": "1",
                  "funding_rounds": [{"amount_raised": 5, "amount_raised_currency": "USD"},
                                     {"amount_raised": 7, "amount_raised_currency": "EUR"}, {"amount_raised": 1}]})
    assert row["key"] == "1" and row["name_norm"] == "acme" and row["is_public"] is True
    assert row["tags"] == ["insurance", "health insurance"] and row["categories"] == ["health insurance", "insurance"]
    assert row["total_funding"] == 6.0 and row["revenue"] is None


def test_stub_employers_come_from_the_position_snapshot():
    job = _source("person")["relationships"][0]
    stub = _props(_values(), job["create_far"], {"_to": "2", "company_name": "B", "company_industry": "Banking",
                                                 "company_categories_and_keywords": ["FinTech", 5]})
    assert stub["key"] == "2" and stub["tags"] == ["banking", "fintech"] and stub["in_corpus"] is False


def test_title_fills_a_missing_seniority():
    job = _source("person")["relationships"][0]
    row = _props(_values(), job["properties"], {"position_title": "Co-Founder & CTO"})
    assert row["seniority"] == "C-Level" and row["title_norm"] == " co founder & cto "


def _data() -> GraphData:
    d = GraphData()
    d.nodes["company"] = {
        "1": {"key": "1", "in_corpus": True, "tags": ["insurance", "health"], "employees": 100,
              "founded_year": 1990, "total_funding": None, "revenue": None},
        "2": {"key": "2", "in_corpus": False, "tags": ["insurance", "banking"], "employees": 300,
              "founded_year": None, "total_funding": None, "revenue": None},
    }
    d.nodes["person"] = {"p1": {"id": "p1", "total_months": 120}, "p2": {"id": "p2", "total_months": 24},
                         "p3": {"id": "p3", "total_months": None}}
    d.links["job"] = [{"seniority": "Senior", "function": "Engineering"}, {"seniority": "Senior", "function": None}]
    return d


def test_vocabulary_files_match_in_order_counts_and_norm(tmp_path):
    emb = FakeEmbedder()
    sizes = build_vocabularies(_data(), CONFIG, emb, tmp_path)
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
    out = stats.field_stats(_data(), CATALOG, SCHEMA.graph)
    assert out["seniority"] == {"values": {"Senior": 2}}
    assert out["function"] == {"values": {"Engineering": 1}}
    yrs = out["years_experience"]
    assert yrs["count"] == 2 and yrs["min"] == 2 and yrs["max"] == 10
    assert set(yrs) == {"count", "min", "max", "p10", "p25", "p50", "p75", "p90"}
    assert out["employer_size"]["count"] == 2 and "revenue" not in out


def test_years_experience_is_compiled_in_months():
    cs = [Constraint(field="years_experience", op=Op.RANGE, value=[5, None], required=False)]
    cypher, params, _ = compile_person_query(cs, 10)
    assert "total_months" in cypher and 60 in params.values()
