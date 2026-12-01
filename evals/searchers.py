"""Things the eval can search with. Each takes a query string and returns a ranked list of Results.

Results are people or companies ("type"). The eval only grades results whose type matches
the query's entity_type, so returning people for a company query scores zero.

HttpSearcher talks to the real service (GET /search?q=&k=), so the eval never depends on
pipeline internals. Bm25Searcher is a plain lexical baseline: a floor to beat, and a second
source of candidates when pooling results for the LLM judge.
"""

import json
import math
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import dataclass

from corpus import load_companies, load_people


@dataclass
class Result:
    id: str
    score: float = 0.0
    type: str = "person"
    # True when the service relaxed the query's hard constraints to return something.
    partial: bool = False
    label: str = ""  # short human-readable description, for reports only


class HttpSearcher:
    name = "http"

    def __init__(self, endpoint: str, send_type: bool = False, timeout: float = 10.0,
                 extra_params: dict | None = None):
        self.endpoint = endpoint
        self.extra_params = extra_params or {}  # e.g. {"backends": "vector,graph"} for ablations
        # Off by default so the eval also tests whether the pipeline infers person vs company itself.
        self.send_type = send_type
        self.timeout = timeout
        # Service-side details of the last search (stage timings, rerank model/cost), for reports.
        self.last_meta: dict = {}

    def search(self, query: str, k: int, entity_type: str | None = None) -> list[Result]:
        params = {"q": query, "k": k, **self.extra_params}
        if self.send_type and entity_type:
            params["type"] = entity_type
        url = f"{self.endpoint}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url, timeout=self.timeout) as response:
            body = json.load(response)
        self.last_meta = {"timings_ms": body.get("timings_ms") or {}, "rerank": body.get("rerank")}
        results = []
        for r in body.get("results", []):
            person_id = r.get("id", r.get("person_id"))
            if person_id is None:
                continue
            results.append(Result(id=str(person_id), score=float(r.get("score") or 0.0), type=r.get("type") or "person",
                                  partial=bool(r.get("partial")), label=_label(r.get("display") or {})))
        return results


def _label(display: dict) -> str:
    """e.g. "Ada Lovelace · Staff Engineer @ Stripe" or "Stripe · financial services"."""
    role = display.get("title") or display.get("headline") or display.get("industry") or ""
    if display.get("company") and display.get("title"):
        role = f"{display['title']} @ {display['company']}"
    return " · ".join(str(x) for x in (display.get("name"), role) if x)[:120]


class Bm25Searcher:
    """Lexical baseline. It is told the query's entity type, which the real pipeline is not."""

    name = "bm25"

    def __init__(self, people_path: str, companies_path: str, k1: float = 1.2, b: float = 0.75):
        self.indexes = {"person": _Bm25Index(k1, b), "company": _Bm25Index(k1, b)}
        for p in load_people(people_path).values():
            self.indexes["person"].add(p.id, " ".join([p.name, p.headline, p.summary, *p.current_titles,
                                                        *p.current_companies, *p.past_companies, *p.schools,
                                                        *p.current_industries]))
        for c in load_companies(companies_path).values():
            self.indexes["company"].add(c.id, " ".join([c.name, c.industry, c.type, c.description, *c.keywords]))
        for index in self.indexes.values():
            index.finish()

    def search(self, query: str, k: int, entity_type: str | None = None) -> list[Result]:
        entity_type = entity_type or "person"
        return [Result(id=i, score=s, type=entity_type) for s, i in self.indexes[entity_type].top(query, k)]


class _Bm25Index:
    def __init__(self, k1: float, b: float):
        self.k1, self.b = k1, b
        self.ids, self.doc_terms = [], []

    def add(self, doc_id: str, text: str):
        self.ids.append(doc_id)
        self.doc_terms.append(Counter(tokenize(text)))

    def finish(self):
        self.doc_lengths = [sum(t.values()) for t in self.doc_terms]
        self.avg_length = sum(self.doc_lengths) / len(self.doc_lengths)
        doc_freq = Counter(term for terms in self.doc_terms for term in terms)
        n = len(self.ids)
        self.idf = {term: math.log(1 + (n - df + 0.5) / (df + 0.5)) for term, df in doc_freq.items()}

    def top(self, query: str, k: int) -> list[tuple[float, str]]:
        terms = [t for t in set(tokenize(query)) if t in self.idf]
        scored = []
        for i, doc in enumerate(self.doc_terms):
            score = 0.0
            for t in terms:
                tf = doc.get(t)
                if tf:
                    norm = self.k1 * (1 - self.b + self.b * self.doc_lengths[i] / self.avg_length)
                    score += self.idf[t] * tf * (self.k1 + 1) / (tf + norm)
            if score > 0:
                scored.append((score, self.ids[i]))
        scored.sort(reverse=True)
        return scored[:k]


STOPWORDS = {"a", "an", "the", "of", "in", "at", "and", "or", "who", "people", "find", "all", "with", "for", "to",
             "work", "works", "working", "currently", "used", "based", "matching", "is", "are", "as", "on",
             "companies", "company"}


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


def timed_search(searcher, query: str, k: int, entity_type: str) -> tuple[list[Result], float, str | None]:
    """Run one search, returning (results, latency in ms, error message or None)."""
    start = time.perf_counter()
    try:
        results = searcher.search(query, k, entity_type)
        error = None
    except Exception as e:  # a failed query is scored as returning nothing, and reported
        results, error = [], f"{type(e).__name__}: {e}"
    return results, (time.perf_counter() - start) * 1000, error
