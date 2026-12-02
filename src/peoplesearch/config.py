"""Runtime configuration, read from environment variables (prefix ``PS_``) or a ``.env`` file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PS_", env_file=".env", extra="ignore")

    # --- data & storage ---------------------------------------------------
    data_dir: Path = Path("data")  # raw corpus files (people*.jsonl, companies*.jsonl)
    index_dir: Path = Path("var/lancedb")  # LanceDB lives on local disk; it is embedded, not a server
    # LanceDB caches index pages (vector partitions, full-text posting lists, scalar index pages) in
    # process memory. Its own defaults are several GB, so on a large index RSS climbs query after query
    # until the container is killed. Bounded here; a larger cache only saves disk reads.
    lance_index_cache_mb: int = 256
    lance_metadata_cache_mb: int = 64
    # Persistent cache of API results (query embeddings, LLM plans), so reruns never pay twice.
    api_cache_path: Path = Path("var/api_cache.sqlite")
    # Optional groups of equivalent names, e.g. [["Facebook", "Meta"]] (see core/synonyms.py).
    synonyms_path: Path = Path("data/synonyms.json")

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "peoplesearch"

    # --- embeddings -------------------------------------------------------
    # Via OpenRouter use the "openai/" prefix; against api.openai.com use plain "text-embedding-3-small".
    embed_model: str = "openai/text-embedding-3-small"
    # Embeddings endpoint and key; unset means "same as the LLM parser" (OpenRouter + its key).
    embed_base_url: str | None = None
    embed_api_key_file: Path | None = None
    embed_concurrency: int = 8  # concurrent API requests during ingest
    embed_request_batch: int = 256  # texts per API request

    # --- LLM query parser (any OpenAI-compatible endpoint; OpenRouter by default) ---
    llm_enabled: bool = True
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "openai/gpt-oss-120b"
    # OpenRouter provider routing: prefer the fastest hosts for this model. Comma separated.
    llm_providers: str = "Cerebras,Groq"
    # OpenRouter reasoning effort for reasoning models ("low", "minimal", ...); empty = don't send one,
    # for models that only think when asked to (sending any effort switches thinking on for some).
    llm_reasoning_effort: str = "low"
    llm_api_key: str | None = None
    # The key is read from this file when llm_api_key is unset, so it never has to live in env/config.
    llm_api_key_file: Path | None = Path("/Users/work_trial/query_router/open_router_key")
    # How long the pipeline waits for the LLM plan before searching the whole query as text instead.
    llm_deadline_ms: int = 650

    # --- verification: a cross-encoder rescoring the fused top candidates against the query ---
    # On by default: in the ablation (122 industry/role queries) it lifted P@10 from 0.42 to 0.53 (main: 0.47) at a p95 of
    # ~530 ms. Requests can override with ?verify=.
    verify_enabled: bool = True
    # rerank-2.5 measured against a matched base gave no gain (P@min 0.516 vs 0.524) and slower reranks.
    verify_model: str = "mongodb/rerank-3-lite"
    verify_depth: int = 30  # fused candidates rescored; 30 beat 50 cold (held-out P@10 0.499 vs 0.482)
    verify_weight: float = 0.5  # share of the blended score taken from the verifier
    # Cards also carry up to 400 characters of profile summary / company description: more for the
    # reranker to judge, but longer documents, so slower. Off until the sweep shows it pays for itself.
    verify_rich_cards: bool = False
    # Cut each card to this many characters before reranking (fewer tokens, ~30 ms faster at depth 30); None = whole card.
    verify_max_chars: int | None = None
    # Whole-request latency budget; the verifier gets what parsing and retrieval left over.
    # 1000 so the verifier fits on most cold queries (target: uncached p90 under 1 s with reranking).
    total_deadline_ms: int = 1000
    # Time the verifier always gets, even when that runs the request past total_deadline_ms. 0 = none.
    # Off: a 400 ms floor pushed 23-28 of 122 cold queries over 1 s with no held-out gain (2026-12-02).
    verify_min_ms: int = 0

    # --- search -----------------------------------------------------------
    default_k: int = 25
    max_graph_candidates: int = 2000
    # Replay up to this many cached LLM plans against the graph before serving, so first queries skip cold
    # planning; bounded by graph_warmup_s.
    graph_warmup_plans: int = 200
    graph_warmup_s: float = 15.0
    # TAGS fields (company industry/categories): a phrase matches vocabulary values at cosine >= tag_tau,
    # at most tag_limit values per field.
    tag_tau: float = 0.7  # tuned on the train split (0.6 -> 0.7: +0.04-0.05 P@10), held on held-out
    tag_limit: int = 300
    # Also admit tags most of whose companies the matched tags already cover (siblings learned from
    # co-occurrence; needs INGEST_VERSION >= 6). Held-out P@10 0.508 -> 0.538, R@20 0.300 -> 0.327.
    tag_sibling_share: float | None = 0.5
    # Experiment, off: drop similarity-only matches carried by more than this share of companies
    # (helped on train, not on held-out).
    tag_max_share: float | None = None
    # Fusion bonus per satisfied soft constraint, in RRF units (core.ranking.RankWeights.soft_match).
    soft_match_weight: float = 0.5
    # Latency: embed the raw query (started while the LLM parses) for vector search, not the plan's text.
    # On by default: cold, it cut total p50/p90 from 888/998 to 783/971 ms and let the verifier run on
    # 112 of 122 queries instead of 74, raising held-out P@10 from 0.495 to 0.514.
    vector_from_query: bool = True
    # Latency: run text search on the raw query while the LLM parses, and reuse it when the plan allows.
    speculative_text: bool = False
    # Experiment, off: text search mode ("vector") when the text query is made only of constraint values
    # the parser normalised into concepts, so stemmed keywords can't match "developer" to "Development".
    concept_text_mode: str | None = None
    # Show the LLM parser the vocabulary values that contain words of the query, so it can answer with
    # real values (resolved from stored vectors, no embedding call). Requests can override with ?hints=.
    vocab_hints: bool = False
    # Optional in-process model (an ONNX export plus tokenizer.json, e.g. bge-small-en-v1.5) used only to
    # add the vocabulary values nearest the whole query to those hints. Its vectors are built with
    # ``peoplesearch vocab-local``. Unset: hints use word matches alone.
    value_embedder_dir: Path | None = None
    value_embedder_pooling: str = "cls"  # "cls" for BGE models, "mean" for MiniLM-style ones
    hint_neighbours: int = 8  # values per vocabulary taken from the local model
    # Retrieval systems searches may use: any of vector, lexical, graph (comma separated), or "all".
    # Requests can override this with ?backends=. Mainly for ablations.
    backends: str = "all"

    def resolved_llm_key(self) -> str | None:
        if self.llm_api_key:
            return self.llm_api_key.strip()
        if self.llm_api_key_file and self.llm_api_key_file.is_file():
            return self.llm_api_key_file.read_text().strip() or None
        return None

    def resolved_embed_base_url(self) -> str:
        return self.embed_base_url or self.llm_base_url

    def resolved_embed_key(self) -> str | None:
        if self.embed_api_key_file and self.embed_api_key_file.is_file():
            return self.embed_api_key_file.read_text().strip() or None
        return self.resolved_llm_key()


@lru_cache
def get_settings() -> Settings:
    return Settings()
