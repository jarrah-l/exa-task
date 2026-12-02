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
from peoplesearch.core.ranking import RankWeights
from peoplesearch.core.target import TargetChooser
from peoplesearch.core.resolution import TagResolver
from peoplesearch.core.routing import route
from peoplesearch.domain.people import build_domain
from peoplesearch.core.synonyms import Synonyms
from peoplesearch.infra.disk_cache import DiskCache
from peoplesearch.infra.embedders import make_embedder
from peoplesearch.infra.lance_store import LanceTextStore
from peoplesearch.core.verify import Verifier
from peoplesearch.infra.neo4j_client import Neo4jClient
from peoplesearch.infra.reranker import OpenRouterReranker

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


def make_verifier(settings: Settings) -> Verifier | None:
    """Built even when verification is off by default, so requests can opt in with ``?verify=true``."""
    key = settings.resolved_llm_key()
    if not key:
        return None
    reranker = OpenRouterReranker(settings.verify_model, key, settings.llm_base_url)
    return Verifier(reranker, settings.verify_depth, settings.verify_weight)


def make_value_embedder(settings: Settings):
    """The in-process value-linking model, or None when not configured or not installed."""
    if not settings.value_embedder_dir:
        return None
    try:
        from .infra.local_embedder import OnnxEmbedder

        return OnnxEmbedder(settings.value_embedder_dir, settings.value_embedder_pooling)
    except (ImportError, OSError) as e:
        log.warning("value embedder unavailable, hints use word matches only: %s", e)
        return None


def build_pipeline(settings: Settings) -> SearchPipeline:
    neo4j, text = make_stores(settings)
    domain = build_domain(neo4j, text, settings.index_dir)
    def warm_text_query(plan) -> None:
        text_query = route(plan, domain.catalog).text_query
        if text_query:
            domain.text.prefetch([text_query])

    chooser = TargetChooser({e.name: e.description for e in domain.entities.values()}, domain.text.embed_queries)
    parser = SpeculativeParser(domain.fallback_parser, make_llm_parser(settings, domain), settings.llm_deadline_ms,
                               on_fast_plan=warm_text_query, choose_target=chooser.choose)
    executor = Executor(domain, max_graph_candidates=settings.max_graph_candidates,
                        weights=RankWeights(soft_match=settings.soft_match_weight))
    local = make_value_embedder(settings)
    tags = TagResolver(domain.catalog, domain.vocabs, domain.text.embed_queries, settings.tag_tau, settings.tag_limit,
                       local_embed=local.embed if local else None, hint_neighbours=settings.hint_neighbours,
                       sibling_share=settings.tag_sibling_share, max_share=settings.tag_max_share)
    return SearchPipeline(domain, parser, executor, Backends.parse(settings.backends), tags,
                          verifier=make_verifier(settings), verify_default=settings.verify_enabled,
                          total_deadline_ms=settings.total_deadline_ms, hints_default=settings.vocab_hints,
                          synonyms=Synonyms.load(settings.synonyms_path), vector_from_query=settings.vector_from_query, speculative=settings.speculative_text)


def warm_graph_from_cache(pipeline: SearchPipeline, settings: Settings) -> int:
    """Replay recent cached LLM plans against the graph (see ``core.warmup``); runs off the request path."""
    from .core.warmup import warm_graph

    plans = DiskCache(settings.api_cache_path, "llm_plans").recent_values(settings.graph_warmup_plans)
    return warm_graph(pipeline.domain, plans, settings.max_graph_candidates, max_plans=settings.graph_warmup_plans)
