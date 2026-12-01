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

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "peoplesearch"

    # --- embeddings -------------------------------------------------------
    embedder: str = "openai"  # openai (API, fast ingest) | fastembed (local CPU) | wordllama (offline tests)
    # Model id for the chosen embedder. For fastembed use e.g. "BAAI/bge-small-en-v1.5". For openai
    # via OpenRouter use the "openai/" prefix; against api.openai.com use plain "text-embedding-3-small".
    embed_model: str = "openai/text-embedding-3-small"
    # Embeddings endpoint and key; unset means "same as the LLM parser" (OpenRouter + its key).
    embed_base_url: str | None = None
    embed_api_key_file: Path | None = None
    embed_concurrency: int = 8  # concurrent API requests during ingest
    embed_request_batch: int = 256  # texts per API request
    # fastembed only: ingest-time parallelism. Each extra worker is a separate process with its own copy of
    # the model and its own ONNX memory arena, so memory grows linearly with this. 1 = a single
    # process (ONNX Runtime still uses several threads inside it).
    embed_workers: int = 1
    embed_batch_size: int = 32

    # --- LLM query parser (any OpenAI-compatible endpoint; OpenRouter by default) ---
    llm_enabled: bool = True
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "openai/gpt-oss-120b"
    # OpenRouter provider routing: prefer the fastest hosts for this model. Comma separated.
    llm_providers: str = "Cerebras,Groq"
    llm_api_key: str | None = None
    # The key is read from this file when llm_api_key is unset, so it never has to live in env/config.
    llm_api_key_file: Path | None = Path("/Users/work_trial/query_router/open_router_key")
    # How long the pipeline waits for the LLM plan before falling back to the rule-based plan.
    llm_deadline_ms: int = 650

    # --- search -----------------------------------------------------------
    default_k: int = 25
    max_graph_candidates: int = 2000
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
