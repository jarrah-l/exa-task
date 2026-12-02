"""Debug traces (``debug=true``): a real LanceDB text store over a toy corpus, a stub graph, no network."""

import asyncio
import hashlib

import numpy as np
import pytest

from peoplesearch.core.domain import Domain
from peoplesearch.core.executor import Executor
from peoplesearch.core.interfaces import GraphHit
from peoplesearch.core.parsing import SpeculativeParser
from peoplesearch.core.pipeline import SearchPipeline
from peoplesearch.domain.people.catalog import CATALOG, ENTITIES, PERSON
from peoplesearch.domain.people.gazetteer import Gazetteer
from peoplesearch.domain.people.resolver import PeopleResolver
from peoplesearch.domain.people.fallback_parser import FallbackParser
from peoplesearch.infra.lance_store import LanceTextStore

PEOPLE = {
    "p1": ("Ada", "Backend engineer at Google working on search ranking"),
    "p2": ("Bo", "Sales leader at Salesforce"),
    "p3": ("Cy", "Senior backend engineer at Google, distributed systems"),
}


class HashEmbedder:
    """Deterministic bag-of-words vectors: enough for a store to rank, no model download."""

    name, dim = "hash", 64

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dim, dtype=np.float32)
        for w in text.lower().split():
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1
        return v / (np.linalg.norm(v) or 1)

    def embed_documents(self, texts):
        return np.stack([self._vec(t) for t in texts])

    def embed_query(self, text):
        return self._vec(text)


class StubGraph:
    def find(self, target, constraints, limit):
        return [GraphHit("p3", soft_matches=1), GraphHit("p1")]

    def describe(self, target, ids):
        return {i: {"name": PEOPLE[i][0]} for i in ids if i in PEOPLE}


class NoLLM:
    name = "llm"

    async def parse(self, query, target=None):
        await asyncio.sleep(1)
        raise AssertionError("should have missed the deadline")


@pytest.fixture(scope="module")
def pipeline(tmp_path_factory) -> SearchPipeline:
    text = LanceTextStore(tmp_path_factory.mktemp("lance"), HashEmbedder())
    text.build_collection("person_chunks", [
        {"chunk_id": f"{pid}:0", "entity_id": pid, "text": body, "kind": "profile", "name": name,
         "is_current": True, "company_key": "1"}
        for pid, (name, body) in PEOPLE.items()
    ])
    gaz = Gazetteer(companies={"google": [("1", 20)]}, schools={}, places={"berlin"}, display={"1": "Google"})
    domain = Domain(name="people", catalog=CATALOG, entities=ENTITIES, default_target=PERSON, graph=StubGraph(),
                    text=text, fallback_parser=FallbackParser(gaz), resolver=PeopleResolver(gaz))
    parser = SpeculativeParser(domain.fallback_parser, NoLLM(), deadline_ms=20)
    return SearchPipeline(domain, parser, Executor(domain))


def test_no_trace_by_default(pipeline):
    resp = asyncio.run(pipeline.search("backend engineers at google", k=5))
    assert resp.trace is None and resp.results


def test_trace_has_every_step(pipeline):
    resp = asyncio.run(pipeline.search("backend engineers at google", k=5, debug=True))
    stages = [e["stage"] for e in resp.trace]
    for stage in ("parse.rules", "parse.llm", "resolve", "route", "graph", "text", "fuse", "names"):
        assert stage in stages, stage
    llm = next(e for e in resp.trace if e["stage"] == "parse.llm")
    assert llm["status"] == "missed deadline"
    text = next(e for e in resp.trace if e["stage"] == "text")
    assert set(text["lists"]) == {"hybrid", "vector", "lexical"}  # both halves of the hybrid search
    names = next(e for e in resp.trace if e["stage"] == "names")["names"]
    assert names["p1"] == "Ada"
    fused = next(e for e in resp.trace if e["stage"] == "fuse")["lists"]["fused"]
    assert [f["id"] for f in fused][: len(resp.results)] == [r.id for r in resp.results]


def test_single_mode_traces_one_list(pipeline):
    from peoplesearch.core.backends import Backends

    resp = asyncio.run(pipeline.search("distributed systems", k=5, backends=Backends.parse("lexical"), debug=True))
    text = next(e for e in resp.trace if e["stage"] == "text")
    assert list(text["lists"]) == ["lexical"]


class DescribingParser:
    """Returns a fixed plan whose text query and semantic text differ, so we can see which one is embedded."""

    async def parse(self, query, target=None):
        from peoplesearch.core.plan import QueryPlan
        return QueryPlan(query=query, target=PERSON, parser="llm", text_query="ranking",
                         semantic_text="An engineer who works on search ranking.")


@pytest.mark.parametrize("mode,expected", [("plan", "ranking"), ("query", "search people"),
                                           ("description", "An engineer who works on search ranking.")])
def test_vector_text_chooses_what_vector_search_embeds(pipeline, mode, expected):
    embedded = []
    text = pipeline.domain.text
    pipe = SearchPipeline(pipeline.domain, DescribingParser(), Executor(pipeline.domain), vector_text=mode)
    original = text.embed_query
    text.embed_query = lambda t: embedded.append(t) or original(t)
    try:
        resp = asyncio.run(pipe.search("search people", k=3))
    finally:
        text.embed_query = original
    assert resp.results
    # In plan mode the store embeds the text query itself, so no separate query embedding is made.
    assert (embedded[-1] if embedded else "ranking") == expected
