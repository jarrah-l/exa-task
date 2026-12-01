"""Composition root: builds stores, domain, parsers and the pipeline from settings.

This is the only module that knows which concrete implementations are in use.
"""

from __future__ import annotations

import logging

from peoplesearch.config import Settings
from peoplesearch.core.backends import Backends
from peoplesearch.core.executor import Executor
from peoplesearch.core.parsing import LLMParser, SpeculativeParser
from peoplesearch.core.pipeline import SearchPipeline
from peoplesearch.core.routing import route
from peoplesearch.domain.people import build_domain
from peoplesearch.infra.disk_cache import DiskCache
from peoplesearch.infra.embedders import make_embedder
from peoplesearch.infra.lance_store import LanceTextStore
from peoplesearch.core.verify import VerifyOptions
from peoplesearch.infra.neo4j_client import Neo4jClient
from peoplesearch.infra.reranker import CachedScorer, OpenRouterReranker

log = logging.getLogger(__name__)


def make_stores(settings: Settings) -> tuple[Neo4jClient, LanceTextStore]:
    neo4j = Neo4jClient(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    log.info("embedder: %s", settings.embed_model)
    embedder = make_embedder(settings)
    return neo4j, LanceTextStore(settings.index_dir, embedder)


def make_llm_parser(settings: Settings, domain) -> LLMParser | None:
    key = settings.resolved_llm_key()
    if not settings.llm_enabled or not key:
        log.warning("LLM parser disabled (no API key found); using rule-based parsing only")
        return None
    from openai import AsyncOpenAI

    client = AsyncOpenAI(base_url=settings.llm_base_url, api_key=key, timeout=5.0, max_retries=0)
    extra: dict = {}
    if "openrouter.ai" in settings.llm_base_url:
        providers = [p.strip() for p in settings.llm_providers.split(",") if p.strip()]
        if providers:
            extra["provider"] = {"order": providers, "allow_fallbacks": True}
        extra["reasoning"] = {"effort": "low"}  # reasoning models: keep thinking short, we need speed
    return LLMParser(domain, client, settings.llm_model, extra_body=extra,
                     disk_cache=DiskCache(settings.api_cache_path, "llm_plans"))


def make_scorer_factory(settings: Settings):
    """Rerank model name -> cached OpenRouter scorer, built on first use, so any request can pick a model."""
    key = settings.resolved_llm_key()
    if not key:
        log.warning("no API key found: reranking unavailable")
        return None
    import httpx

    client = httpx.AsyncClient(timeout=5.0)  # shared, so every model reuses warm connections
    cache = DiskCache(settings.api_cache_path, "rerank_scores")
    scorers: dict[str, CachedScorer] = {}

    def scorer_for(model: str) -> CachedScorer:
        if model not in scorers:
            scorers[model] = CachedScorer(OpenRouterReranker(model, key, settings.llm_base_url, client=client),
                                          model, cache)
        return scorers[model]

    return scorer_for


def build_pipeline(settings: Settings) -> SearchPipeline:
    neo4j, text = make_stores(settings)
    domain = build_domain(neo4j, text, settings.index_dir)
    def warm_text_query(plan) -> None:
        text_query = route(plan, domain.catalog).text_query
        if text_query:
            domain.text.prefetch([text_query])

    parser = SpeculativeParser(domain.rule_parser, make_llm_parser(settings, domain), settings.llm_deadline_ms,
                               on_fast_plan=warm_text_query)
    executor = Executor(domain, max_graph_candidates=settings.max_graph_candidates)
    verify = VerifyOptions(settings.verify_enabled, settings.verify_model, settings.verify_depth,
                           settings.verify_weight)
    return SearchPipeline(domain, parser, executor, Backends.parse(settings.backends),
                          scorer_for=make_scorer_factory(settings), verify=verify,
                          total_deadline_ms=settings.total_deadline_ms)
