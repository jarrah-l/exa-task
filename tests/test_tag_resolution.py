"""TAGS resolution: vocabulary search, batched embedding, fallbacks, the Cypher clause and pipeline wiring."""

import asyncio
import json

import numpy as np

from peoplesearch.core import trace
from peoplesearch.core.domain import Domain
from peoplesearch.core.plan import Constraint, Op, QueryPlan
from peoplesearch.core.pipeline import SearchPipeline
from peoplesearch.core.resolution import TagResolver
from peoplesearch.core.vocab import VocabIndex
from peoplesearch.domain.people.catalog import CATALOG
from peoplesearch.domain.people.graph import compile_company_query, compile_person_query

# Three orthogonal axes: "ai", "bank", "food". Values sit at known angles from them.
AXES = {"artificial intelligence": [1, 0, 0], "banking": [0, 1, 0], "restaurants": [0, 0, 1]}
VALUES = [("machine learning", [0.8, 0.6, 0]), ("ai", [1, 0, 0]), ("fintech", [0.1, 0.9, 0.2]),
          ("pizza", [0, 0.1, 1]), ("robotics", [0.5, 0.0, 0.85])]


def _unit(v):
    v = np.array(v, dtype=np.float32)
    return v / np.linalg.norm(v)


def write_vocab(tmp_path, name="company_tags"):
    d = tmp_path / "vocab"
    d.mkdir()
    (d / f"{name}.values.json").write_text(json.dumps([{"value": v, "count": i + 1} for i, (v, _) in enumerate(VALUES)]))
    np.save(d / f"{name}.npy", np.stack([_unit(x) for _, x in VALUES]))
    return VocabIndex.for_index_dir(tmp_path, name)


class FakeEmbed:
    def __init__(self):
        self.calls = []

    def __call__(self, texts):
        self.calls.append(list(texts))
        return np.stack([_unit(AXES[t]) for t in texts])


def _plan(*pairs):
    return QueryPlan(query="q", target="person", constraints=[Constraint(field=f, op=Op.MATCH, value=v) for f, v in pairs])


def test_match_orders_thresholds_and_caps(tmp_path):
    vocab = write_vocab(tmp_path)
    hits = vocab.match(_unit([1, 0, 0]), tau=0.6, limit=10)
    assert [h[0] for h in hits] == ["ai", "machine learning"]
    assert hits[0][1] > hits[1][1] >= 0.6 and hits[0][2] == 2  # count carried through
    assert [h[0] for h in vocab.match(_unit([1, 0, 0]), tau=0.6, limit=1)] == ["ai"]
    assert vocab.match(_unit([0, 0, 1]), tau=0.999, limit=5) == []


def test_missing_vocab_is_unavailable(tmp_path):
    vocab = VocabIndex.for_index_dir(tmp_path, "company_tags")
    assert not vocab.available and vocab.match(_unit([1, 0, 0]), 0.0, 5) == []


def test_resolution_batches_one_embedding_call_and_unions(tmp_path):
    embed = FakeEmbed()
    resolver = TagResolver(CATALOG, {"company_tags": write_vocab(tmp_path)}, embed, tau=0.6, limit=300)
    plan = _plan(("employer_industry", ["artificial intelligence", "banking"]), ("employer_industry", ["artificial intelligence"]),
                 ("title", ["engineer"]))
    with trace.tracing() as t:
        resolver.resolve(plan)
    assert len(embed.calls) == 1 and embed.calls[0] == ["artificial intelligence", "banking"]
    assert plan.constraints[0].resolved == ["ai", "fintech", "machine learning"]  # best similarity first
    assert plan.constraints[1].resolved == ["ai", "machine learning"]
    assert plan.constraints[2].resolved is None
    event = next(e for e in t.events if e["stage"] == "resolve.tags")
    assert event["phrases"][0]["top"][0]["value"] == "ai"


def test_unavailable_or_no_match_falls_back_with_note(tmp_path):
    embed = FakeEmbed()
    plan = _plan(("industry", ["banking"]))
    TagResolver(CATALOG, {"company_tags": VocabIndex.for_index_dir(tmp_path, "company_tags")}, embed).resolve(plan)
    assert plan.constraints[0].resolved is None and plan.notes and not embed.calls

    plan = _plan(("industry", ["banking"]))
    TagResolver(CATALOG, {"company_tags": write_vocab(tmp_path)}, embed, tau=0.999).resolve(plan)
    assert plan.constraints[0].resolved is None and "banking" in plan.notes[0]


def test_cypher_exact_when_resolved_else_keywords():
    resolved = Constraint(field="industry", op=Op.MATCH, value=["ai"], resolved=["ai", "machine learning"])
    cypher, params = compile_company_query([resolved], 10)
    assert "any(t IN c.tags WHERE t IN $p0)" in cypher and params["p0"] == ["ai", "machine learning"]
    cypher, _ = compile_company_query([Constraint(field="industry", op=Op.MATCH, value=["ai"])], 10)
    assert "industry_norm CONTAINS" in cypher and ".tags" not in cypher
    cypher, _, _ = compile_person_query(
        [Constraint(field="employer_industry", op=Op.MATCH, value=["ai"], resolved=["ai"])], 10)
    assert ".tags WHERE t IN" in cypher


def test_pipeline_runs_tag_resolution(tmp_path):
    embed = FakeEmbed()
    resolver = TagResolver(CATALOG, {"company_tags": write_vocab(tmp_path)}, embed)
    seen = {}

    class Parser:
        name = "p"

        async def parse(self, query, target=None):
            return _plan(("employer_industry", ["restaurants"]))

    class Exec:
        def retrieve(self, ex, k, depth=0):
            seen["graph"] = ex.graph
            from peoplesearch.core.executor import Retrieval
            return Retrieval([])

        def finish(self, ex, retrieval, k):
            from peoplesearch.core.executor import ExecutionResult
            return ExecutionResult([])

    class Res:
        def resolve(self, plan):
            return plan

    domain = Domain(name="d", catalog=CATALOG, entities={}, default_target="person", graph=None, text=None,
                    fallback_parser=None, resolver=Res())
    resp = asyncio.run(SearchPipeline(domain, Parser(), Exec(), tags=resolver).search("q"))
    assert resp.plan.constraints[0].resolved == ["pizza", "robotics"] and len(embed.calls) == 1


# ---------------------------------------------------------------- values without an embedding call

def test_phrase_that_is_a_value_resolves_from_its_stored_vector(tmp_path):
    vocab = write_vocab(tmp_path)
    embed = FakeEmbed()
    resolver = TagResolver(CATALOG, {"company_tags": vocab}, embed, tau=0.6)
    plan = resolver.resolve(_plan(("employer_industry", ["AI"])))
    assert embed.calls == []  # "ai" is a value: its ingest-time vector is used
    assert plan.constraints[0].resolved == ["ai", "machine learning"]
    plan = resolver.resolve(_plan(("employer_industry", ["ai", "banking"])))
    assert embed.calls == [["banking"]]  # only the phrase that is not a value is embedded
    assert set(plan.constraints[0].resolved) == {"ai", "machine learning", "fintech"}


def test_containing_finds_values_holding_runs_of_query_words(tmp_path):
    vocab = write_vocab(tmp_path)
    assert vocab.has("Machine Learning") == "machine learning" and vocab.has("learning") is None
    found = dict(vocab.containing("experienced machine learning devs at ai companies"))
    assert set(found) == {"machine learning", "ai"}
    assert vocab.containing("pizza", per_phrase=1) == [("pizza", 4)]


def test_hints_list_values_per_field_for_the_target_and_reach_the_parser(tmp_path):
    vocab = write_vocab(tmp_path)
    resolver = TagResolver(CATALOG, {"company_tags": vocab}, FakeEmbed())
    hint = resolver.hints("devs at ai companies", "person")
    assert '- employer_industry: "ai" (2)' in hint and "- industry:" not in hint
    assert resolver.hints("nothing relevant here", "person") is None

    seen = []

    class Parser:
        name = "fake"

        async def parse(self, query, target=None, hints=None):
            seen.append(hints)
            return QueryPlan(query=query, target="person")

    class Exec:
        def retrieve(self, ex, k, depth):
            from peoplesearch.core.executor import Retrieval
            return Retrieval(fused=[], notes=[], timings_ms={})

        def finish(self, ex, retrieval, k):
            from peoplesearch.core.executor import ExecutionResult
            return ExecutionResult(results=[], notes=[], timings_ms={})

    domain = Domain("t", CATALOG, {}, "person", graph=None, text=None, fallback_parser=None,
                    resolver=type("R", (), {"resolve": staticmethod(lambda p: p)})())
    pipe = SearchPipeline(domain, Parser(), Exec(), tags=resolver)
    asyncio.run(pipe.search("ai people", hints=True))
    asyncio.run(pipe.search("ai people"))
    assert seen[0] and '"ai"' in seen[0] and seen[1] is None


def test_hints_add_values_nearest_the_whole_query_from_the_local_model(tmp_path):
    from peoplesearch.core.vocab_build import write_local_vectors

    vocab = write_vocab(tmp_path)
    # A stand-in local model: two dimensions, "food" queries point at pizza.
    space = {"machine learning": [1, 0], "ai": [1, 0.1], "fintech": [0.2, 1], "pizza": [0, 1], "robotics": [1, 1]}

    class Local:
        def embed(self, texts):
            return np.stack([_unit(space.get(t, [0.05, 1])) for t in texts])

    assert write_local_vectors("company_tags", Local(), tmp_path / "vocab") == 5
    vocab = VocabIndex.for_index_dir(tmp_path, "company_tags")  # reload with the local vectors
    assert vocab.has_local and [v for v, _, _ in vocab.nearest_local(_unit([0, 1]), 2)] == ["pizza", "fintech"]
    resolver = TagResolver(CATALOG, {"company_tags": vocab}, FakeEmbed(), local_embed=Local().embed, hint_neighbours=1)
    hint = resolver.hints("where to eat", "person")  # no word of the query is a value
    assert hint and '"pizza"' in hint
    assert TagResolver(CATALOG, {"company_tags": vocab}, FakeEmbed()).hints("where to eat", "person") is None


def test_stale_local_vectors_are_ignored(tmp_path):
    vocab = write_vocab(tmp_path)
    np.save(tmp_path / "vocab" / "company_tags.local.npy", np.ones((2, 3), dtype=np.float32))
    assert VocabIndex.for_index_dir(tmp_path, "company_tags").has_local is False


def test_siblings_and_share_come_from_value_co_occurrence(tmp_path):
    from collections import Counter

    from peoplesearch.core.vocab_build import write_vocabulary

    class Embed:
        def embed(self, texts):
            return np.stack([_unit(dict(VALUES).get(t, [0.3, 0.3, 0.3])) for t in texts])

    # Twelve records carry ai, ten of them also machine learning; machine learning appears once more alone.
    # robotics mostly sits elsewhere, and "word processor" sits on a single ai record: a full overlap on
    # one record is no evidence of kinship.
    carriers = ([["ai", "machine learning"]] * 10 + [["ai", "robotics"], ["ai", "word processor"], ["machine learning"]]
                + [["robotics"]] * 3 + [["pizza"], ["fintech"]])
    counts = Counter(v for vs in carriers for v in vs)
    write_vocabulary("company_tags", counts, Embed(), tmp_path / "vocab", carriers=carriers)
    vocab = VocabIndex.for_index_dir(tmp_path, "company_tags")
    assert vocab.share("ai") == 12 / 18
    assert vocab.siblings(["ai"], 0.5, 10) == ["machine learning"]

    resolver = TagResolver(CATALOG, {"company_tags": vocab}, FakeEmbed(), tau=0.99, sibling_share=0.5, max_share=0.2)
    plan = resolver.resolve(_plan(("employer_industry", ["ai"])))
    assert plan.constraints[0].resolved == ["ai", "machine learning"]  # exact value kept despite its share
