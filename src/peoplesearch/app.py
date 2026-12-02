"""Composition root: builds stores, domain, parsers and the pipeline from settings.

This is the only module that knows which concrete implementations are in use.
"""

from __future__ import annotations

import logging

from peoplesearch.config import Settings
from peoplesearch.core.backends import Backends
from peoplesearch.core.executor import Executor
from peoplesearch.core.parsing import LLMParser, RawQueryParser, SpeculativeParser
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
from peoplesearch.infra.reranker import CachedScorer, OpenRouterReranker

log = logging.getLogger(__name__)


def make_stores(settings: Settings) -> tuple[Neo4jClient, LanceTextStore]:
    neo4j = Neo4jClient(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
    log.info("embedder: %s", settings.embed_model)
    embedder = make_embedder(settings)
    return neo4j, LanceTextStore(settings.index_dir, embedder, settings.lance_index_cache_mb,
                                  settings.lance_metadata_cache_mb)


def make_llm_parser(settings: Settings, domain) -> LLMParser | None:
    key = settings.resolved_llm_key()
    if not settings.llm_enabled or not key:
        log.warning("LLM parser disabled (no API key found); searching every query as plain text")
        return None
    from openai import AsyncOpenAI

    client = AsyncOpenAI(base_url=settings.llm_base_url, api_key=key, timeout=5.0, max_retries=0)
    extra: dict = {}
    if "openrouter.ai" in settings.llm_base_url:
        providers = [p.strip() for p in settings.llm_providers.split(",") if p.strip()]
        if providers:
            extra["provider"] = {"order": providers, "allow_fallbacks": True}
        if settings.llm_reasoning_effort:  # reasoning models: keep thinking short, we need speed
            extra["reasoning"] = {"effort": settings.llm_reasoning_effort}
    return LLMParser(domain, client, settings.llm_model, extra_body=extra,
                     disk_cache=DiskCache(settings.api_cache_path, "llm_plans"))


def make_scorer_factory(settings: Settings):
    """Rerank model name -> cached OpenRouter scorer, built on first use, so any request can pick a model."""
    key = settings.resolved_llm_key()
    if not key:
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


def make_verifier(settings: Settings, scorer_for) -> Verifier | None:
    """Built even when verification is off by default, so requests can opt in with ``?verify=true``."""
    if scorer_for is None:
        return None
    return Verifier(scorer_for(settings.verify_model), settings.verify_depth, settings.verify_weight,
                    model=settings.verify_model, max_chars=settings.verify_max_chars)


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
    domain = build_domain(neo4j, text, settings.index_dir, rich_cards=settings.verify_rich_cards)
    def warm_text_query(plan) -> None:
        text_query = route(plan, domain.catalog).text_query
        if text_query:
            domain.text.prefetch([text_query])

    chooser = TargetChooser({e.name: e.description for e in domain.entities.values()}, domain.text.embed_queries)
    parser = SpeculativeParser(RawQueryParser(domain.default_target), make_llm_parser(settings, domain), settings.llm_deadline_ms,
                               on_fast_plan=warm_text_query, choose_target=chooser.choose)
    executor = Executor(domain, max_graph_candidates=settings.max_graph_candidates,
                        weights=RankWeights(soft_match=settings.soft_match_weight))
    local = make_value_embedder(settings)
    tags = TagResolver(domain.catalog, domain.vocabs, domain.text.embed_queries, settings.tag_tau, settings.tag_limit,
                       local_embed=local.embed if local else None, hint_neighbours=settings.hint_neighbours,
                       sibling_share=settings.tag_sibling_share, max_share=settings.tag_max_share)
    scorer_for = make_scorer_factory(settings)
    return SearchPipeline(domain, parser, executor, Backends.parse(settings.backends), tags,
                          scorer_for=scorer_for, verifier=make_verifier(settings, scorer_for), verify_default=settings.verify_enabled,
                          total_deadline_ms=settings.total_deadline_ms, hints_default=settings.vocab_hints,
                          synonyms=Synonyms.load(settings.synonyms_path), vector_from_query=settings.vector_from_query, speculative=settings.speculative_text,
                          concept_text_mode=settings.concept_text_mode, verify_min_ms=settings.verify_min_ms)


def warm_graph_from_cache(pipeline: SearchPipeline, settings: Settings) -> int:
    """Replay recent cached LLM plans against the graph (see ``core.warmup``), before the API serves."""
    from .core.warmup import warm_graph

    plans = DiskCache(settings.api_cache_path, "llm_plans").recent_values(settings.graph_warmup_plans)
    return warm_graph(pipeline.domain, plans, settings.max_graph_candidates, max_plans=settings.graph_warmup_plans,
                       budget_s=settings.graph_warmup_s)
