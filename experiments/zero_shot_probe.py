"""Probe for the zero-shot query-understanding design: does data-derived value resolution work, and
how long does each candidate stage take?

Not part of the service. It answers two questions with real OpenAI embeddings and OpenRouter calls:

1. Value resolution. Embed every distinct value of the open-vocabulary fields (company categories and
   industries over all employers, job titles, departments, levels) and show which values a query
   concept lands on, and how many employers an "ai" filter would pass at several cosine thresholds,
   compared with the substring (main) and word-boundary (PR 18) tests.
2. Latency per stage, p50/p90 over repeated calls: query embedding (single and batched), the current
   LLM parse prompt, a schema-only prompt, a reranker over 50 person cards, and the Jev decision model
   over 50 cards in parallel.

It also reranks a deliberately noisy pool for "experienced devs from ai companies" so the reranker's
precision can be eyeballed.

Usage (from the repo root, in the project venv):
    python experiments/zero_shot_probe.py --data data/5k_connected.zip \
        --key-file /Users/work_trial/query_router/open_router_key --out var/zs_probe
Embeddings are cached in --out, so reruns only pay for the latency calls (a few cents in total).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import io
import json
import random
import re
import statistics
import sys
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from openai import AsyncOpenAI, OpenAI

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

API = "https://openrouter.ai/api/v1"
EMBED_MODEL = "openai/text-embedding-3-small"
PARSE_MODEL = "openai/gpt-oss-120b"
PROVIDERS = {"order": ["Cerebras", "Groq"], "allow_fallbacks": True}

CATEGORY_PROBES = ["ai", "ai companies", "fintech", "hedge fund", "insurance", "crypto", "healthcare",
                   "developer tools", "climate tech", "consumer social apps", "cybersecurity", "retail"]
TITLE_PROBES = ["experienced developer", "backend engineer", "sales leader", "head of AI", "founder",
                "recruiter", "data scientist"]
LEVEL_PROBES = ["experienced", "senior", "executive", "leader", "individual contributor", "devs"]
DEPARTMENT_PROBES = ["devs", "sales leaders", "people ops", "growth", "ml research"]
LATENCY_QUERIES = ["experienced devs from ai companies", "sales leaders at salesforce",
                   "senior backend engineers in Berlin", "people that work at google",
                   "companies similar to stripe with more than 500 employees", "stanford grads who founded fintech startups",
                   "product designers who used to work at airbnb", "vcs who invest in climate tech",
                   "CTOs at series A healthcare companies", "former google engineers now at startups"]


# ---------------------------------------------------------------- data

def open_jsonl(data: Path, stem: str):
    """Yield records from <stem>.jsonl, either inside the zip or in a directory."""
    if data.suffix == ".zip":
        with zipfile.ZipFile(data) as z:
            name = next(n for n in z.namelist() if n.endswith(f"{stem}.jsonl"))
            with z.open(name) as raw:
                for line in io.TextIOWrapper(raw, encoding="utf-8"):
                    if line.strip():
                        yield json.loads(line)
    else:
        with open(next(data.glob(f"**/{stem}.jsonl")), encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)


def as_list(v) -> list[str]:
    if not v:
        return []
    return [str(x).strip().lower() for x in (v if isinstance(v, list) else [v]) if str(x).strip()]


def load_corpus(data: Path):
    employers: dict[str, dict] = {}
    for c in open_jsonl(data, "companies_sf_5k"):
        employers[str(c["company_id"])] = {"name": c.get("company_name"), "industry": c.get("industry"),
                                           "cats": as_list(c.get("categories_and_keywords"))}
    people, titles, depts, levels = [], Counter(), Counter(), Counter()
    for p in open_jsonl(data, "people_sf_5k"):
        jobs = []
        for e in p.get("experience") or []:
            cid = str(e.get("company_id") or f"name:{e.get('company_name')}")
            employers.setdefault(cid, {"name": e.get("company_name"), "industry": e.get("company_industry"),
                                       "cats": as_list(e.get("company_categories_and_keywords"))})
            title = (e.get("position_title") or "").strip()
            titles[title.lower()] += 1
            depts[e.get("department") or ""] += 1
            levels[e.get("management_level") or ""] += 1
            jobs.append({"title": title, "company": e.get("company_name"), "cid": cid,
                         "current": e.get("active_experience") in (1, True, "1"), "dept": e.get("department"),
                         "level": e.get("management_level"), "from": e.get("date_from_year"), "to": e.get("date_to_year")})
        people.append({"id": p.get("id"), "name": p.get("full_name"), "headline": p.get("headline") or "",
                       "months": p.get("total_experience_duration_months"), "jobs": jobs})
    return employers, people, titles, depts, levels


# ---------------------------------------------------------------- embeddings with a disk cache

class Embedder:
    def __init__(self, key: str, cache_dir: Path):
        self.client = OpenAI(base_url=API, api_key=key, timeout=60, max_retries=3)
        self.cache_dir = cache_dir

    def embed_vocab(self, name: str, texts: list[str]) -> np.ndarray:
        """Unit vectors (float16) for texts, cached on disk by the vocabulary's content hash."""
        digest = hashlib.sha256("\x1f".join(texts).encode()).hexdigest()[:16]
        path = self.cache_dir / f"{name}-{digest}.npy"
        if path.exists():
            return np.load(path)
        out = np.zeros((len(texts), 1536), dtype=np.float16)
        batches = [(i, texts[i:i + 512]) for i in range(0, len(texts), 512)]

        def run(batch):
            i, chunk = batch
            resp = self.client.embeddings.create(model=EMBED_MODEL, input=chunk)
            return i, np.array([d.embedding for d in resp.data], dtype=np.float32)

        with ThreadPoolExecutor(8) as pool:
            for i, vecs in pool.map(run, batches):
                vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
                out[i:i + len(vecs)] = vecs.astype(np.float16)
        np.save(path, out)
        return out

    def embed(self, texts: list[str]) -> np.ndarray:
        resp = self.client.embeddings.create(model=EMBED_MODEL, input=texts)
        v = np.array([d.embedding for d in resp.data], dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)


def nearest(vocab: list[str], mat: np.ndarray, q: np.ndarray, k: int, counts: Counter | None = None):
    sims = mat @ q.astype(np.float16)
    top = np.argsort(-sims)[:k]
    return [(vocab[i], round(float(sims[i]), 3), counts[vocab[i]] if counts else None) for i in top]


# ---------------------------------------------------------------- latency helpers

def pct(xs: list[float]) -> dict:
    xs = sorted(xs)
    return {"n": len(xs), "p50": round(statistics.median(xs)), "p90": round(xs[int(0.9 * (len(xs) - 1))]),
            "min": round(xs[0]), "max": round(xs[-1])}


def timed(fn, *a, **kw):
    t0 = time.perf_counter()
    out = fn(*a, **kw)
    return (time.perf_counter() - t0) * 1000, out


def post(key: str, url: str, body: dict) -> dict:
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def card(p: dict) -> str:
    """The text a reranker sees for a person: headline, experience total, current and recent jobs."""
    jobs = sorted(p["jobs"], key=lambda j: (not j["current"], -(j["from"] or 0)))[:4]
    lines = [f"{p['name']}: {p['headline']}"]
    if p["months"]:
        lines.append(f"Total experience: {int(p['months']) // 12} years")
    for j in jobs:
        span = f"{j['from'] or '?'}-{'now' if j['current'] else (j['to'] or '?')}"
        lines.append(f"{'Current' if j['current'] else 'Past'}: {j['title']} at {j['company']} ({span})")
    return "\n".join(lines)


def ngrams(q: str, n: int = 3) -> list[str]:
    w = re.findall(r"[a-z0-9&+#.]+", q.lower())
    return list(dict.fromkeys(" ".join(w[i:i + k]) for k in range(1, n + 1) for i in range(len(w) - k + 1)))


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/5k_connected.zip"))
    ap.add_argument("--key-file", type=Path, default=Path("/Users/work_trial/query_router/open_router_key"))
    ap.add_argument("--out", type=Path, default=Path("var/zs_probe"))
    ap.add_argument("--reps", type=int, default=15)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    key = args.key_file.read_text().strip()
    report: dict = {}
    random.seed(7)

    t0 = time.perf_counter()
    employers, people, titles, depts, levels = load_corpus(args.data)
    cat_count = Counter()  # value -> number of employers carrying it (categories and industries together)
    for e in employers.values():
        for v in set(e["cats"] + as_list(e["industry"])):
            cat_count[v] += 1
    cat_vocab = sorted(cat_count)
    title_vocab = sorted(t for t in titles if t)
    dept_vocab = sorted(d for d in depts if d)
    level_vocab = sorted(l for l in levels if l)
    report["vocab_sizes"] = {"employers": len(employers), "category_values": len(cat_vocab),
                             "titles": len(title_vocab), "departments": len(dept_vocab), "levels": len(level_vocab)}
    print("vocab", report["vocab_sizes"], f"loaded in {time.perf_counter() - t0:.0f}s", flush=True)

    emb = Embedder(key, args.out)
    t0 = time.perf_counter()
    cat_mat = emb.embed_vocab("categories", cat_vocab)
    title_mat = emb.embed_vocab("titles", title_vocab)
    dept_mat = emb.embed_vocab("departments", dept_vocab)
    level_mat = emb.embed_vocab("levels", level_vocab)
    report["vocab_embed_s"] = round(time.perf_counter() - t0, 1)
    print(f"vocab embedded in {report['vocab_embed_s']}s", flush=True)

    # ---- 1. value resolution
    res: dict = {}
    for probes, vocab, mat, counts, k in [
        (CATEGORY_PROBES, cat_vocab, cat_mat, cat_count, 25),
        (TITLE_PROBES, title_vocab, title_mat, titles, 20),
        (LEVEL_PROBES, level_vocab, level_mat, levels, len(level_vocab)),
        (DEPARTMENT_PROBES, dept_vocab, dept_mat, depts, 6),
    ]:
        qv = emb.embed(probes)
        for probe, v in zip(probes, qv):
            res[f"{'cat' if vocab is cat_vocab else 'title' if vocab is title_vocab else 'level' if vocab is level_vocab else 'dept'}:{probe}"] = nearest(vocab, mat, v, k, counts)
    report["nearest_values"] = res

    # How many employers an "ai" industry filter passes, by method.
    ai_vec = emb.embed(["ai"])[0].astype(np.float16)
    sims = cat_mat @ ai_vec
    sim_of = dict(zip(cat_vocab, sims.astype(np.float32)))
    word = re.compile(r"\bai\b")
    counts = {"substring 'ai' (main)": sum(any("ai" in c for c in e["cats"]) for e in employers.values()),
              "whole word 'ai' (PR 18)": sum(any(word.search(c) for c in e["cats"]) for e in employers.values())}
    examples = {}
    for tau in (0.45, 0.5, 0.55, 0.6, 0.65, 0.7):
        matched_vals = {v for v, s in sim_of.items() if s >= tau}
        hit = [e for e in employers.values() if matched_vals & set(e["cats"] + as_list(e["industry"]))]
        counts[f"cosine >= {tau}"] = len(hit)
        # values just above the threshold: the riskiest ones this threshold lets in
        margin = sorted(((s, v) for v, s in sim_of.items() if tau <= s < tau + 0.03), reverse=True)[:12]
        examples[str(tau)] = {"values_matched": len(matched_vals), "values_at_margin": [v for _, v in margin],
                              "sample_employers": [e["name"] for e in random.sample(hit, min(10, len(hit)))]}
    report["ai_filter_counts"] = counts
    report["ai_filter_threshold_examples"] = examples
    print("ai filter", counts, flush=True)

    # ---- 2. latency
    lat: dict = {}
    reps = args.reps
    singles = [timed(emb.embed, [f"{q} {i}"])[0] for i, q in zip(range(reps), (LATENCY_QUERIES * 3))]
    lat["embed 1 string"] = pct(singles)
    batch = [timed(emb.embed, ngrams(f"{q} {i}"))[0] for i, q in zip(range(reps), (LATENCY_QUERIES * 3))]
    lat["embed query n-grams (~15-25 strings, one call)"] = pct(batch)
    mat_t = []
    for _ in range(reps):
        q = emb.embed(["fintech"])[0]
        t = time.perf_counter()
        _ = np.argsort(-(cat_mat @ q.astype(np.float16)))[:50]
        mat_t.append((time.perf_counter() - t) * 1000)
    lat[f"in-memory NN over {len(cat_vocab)} values (numpy fp16)"] = {k: round(v, 1) if isinstance(v, float) else v
                                                                      for k, v in pct(mat_t).items()}

    from peoplesearch.core.parsing import render_prompt
    from peoplesearch.domain.people.catalog import CATALOG, ENTITIES
    from peoplesearch.domain.people.prompts import EXAMPLES, GUIDANCE
    full_domain = SimpleNamespace(entities=ENTITIES, catalog=CATALOG, llm_guidance=GUIDANCE, llm_examples=EXAMPLES)
    slim_domain = SimpleNamespace(entities=ENTITIES, catalog=CATALOG, llm_guidance="", llm_examples=[])
    aclient = AsyncOpenAI(base_url=API, api_key=key, timeout=10, max_retries=0)

    async def parse_once(system: str, q: str):
        t = time.perf_counter()
        r = await aclient.chat.completions.create(
            model=PARSE_MODEL, temperature=0, max_tokens=600, response_format={"type": "json_object"},
            messages=[{"role": "system", "content": system}, {"role": "user", "content": q}],
            extra_body={"provider": PROVIDERS, "reasoning": {"effort": "low"}})
        return (time.perf_counter() - t) * 1000, r.choices[0].message.content, getattr(r, "provider", None)

    async def parse_bench(system: str):
        ms, outs = [], []
        for i in range(reps):
            q = LATENCY_QUERIES[i % len(LATENCY_QUERIES)] + ("" if i < len(LATENCY_QUERIES) else f" (#{i})")
            try:
                t, content, prov = await parse_once(system, q)
                ms.append(t)
                outs.append({"q": q, "ms": round(t), "provider": prov, "plan": content})
            except Exception as e:  # noqa: BLE001 - record and keep measuring
                outs.append({"q": q, "error": repr(e)[:200]})
        return ms, outs

    for label, dom in [("current prompt", full_domain), ("schema-only prompt", slim_domain)]:
        system = render_prompt(dom)
        ms, outs = asyncio.run(parse_bench(system))
        lat[f"LLM parse, {label} ({len(system)} chars), {PARSE_MODEL}"] = pct(ms) if ms else {"errors": len(outs)}
        report[f"parses ({label})"] = outs
        print(label, lat.get(f"LLM parse, {label} ({len(system)} chars), {PARSE_MODEL}"), flush=True)

    # ---- 3. reranker + decision model over a deliberately noisy pool
    query = "experienced devs from ai companies"
    def substring_ai(cid):
        return any("ai" in c for c in employers.get(cid, {}).get("cats", []))
    pool = [p for p in people if any(j["current"] and j["dept"] == "Engineering and Technical" and substring_ai(j["cid"])
                                    for j in p["jobs"])]
    pool += random.sample([p for p in people if any(j["current"] and substring_ai(j["cid"]) for j in p["jobs"])], 25)
    pool = random.sample(list({p["id"]: p for p in pool}.values()), 50)
    docs = [card(p) for p in pool]
    rerank = {}
    for model in ("cohere/rerank-5-fast", "mongodb/rerank-3-lite"):
        ms, last = [], None
        for _ in range(max(5, reps // 3)):
            try:
                t, reply = timed(post, key, f"{API}/rerank", {"model": model, "query": query, "documents": docs})
                ms.append(t)
                last = reply
            except Exception as e:  # noqa: BLE001
                rerank[model] = {"error": repr(e)[:300]}
                break
        if last:
            scores = [0.0] * len(docs)
            for r in last.get("results") or last.get("data") or []:
                scores[r["index"]] = float(r.get("relevance_score", r.get("score", 0.0)))
            order = sorted(range(len(docs)), key=lambda i: -scores[i])
            rerank[model] = {"latency_50_docs": pct(ms),
                             "top10": [(round(scores[i], 3), docs[i].split("\n")[0][:90],
                                        [l for l in docs[i].split("\n") if l.startswith("Current")][:2]) for i in order[:10]],
                             "bottom5": [(round(scores[i], 3), docs[i].split("\n")[0][:90],
                                          [l for l in docs[i].split("\n") if l.startswith("Current")][:2]) for i in order[-5:]]}
        print(model, rerank.get(model, {}).get("latency_50_docs"), flush=True)
    report["rerank"] = rerank

    def decide(doc):
        body = {"model": "typesafe/jev-1.14", "state": doc, "questions": {
            "dev": {"type": "noul", "instructions": "Is this person currently a software developer or engineer (an individual contributor writing code)?"},
            "exp": {"type": "noul", "instructions": "Does this person have substantial professional experience (roughly 5+ years)?"},
            "ai": {"type": "noul", "instructions": "Is this person's current employer an AI company (its main product is built on AI/ML)?"}}}
        t, reply = timed(post, key, "https://openrouter.ai/api/alpha/decisions", body)
        return t, {k: (v or {}).get("noul") for k, v in (reply.get("answers") or {}).items()}

    try:
        jev_wall = []
        jev_out = None
        for _ in range(3):
            t = time.perf_counter()
            with ThreadPoolExecutor(50) as pool_exec:
                jev_out = list(pool_exec.map(decide, docs))
            jev_wall.append((time.perf_counter() - t) * 1000)
        per_call = [t for t, _ in jev_out]
        scored = sorted(zip(docs, [a for _, a in jev_out]), key=lambda x: -min((v or 0) for v in x[1].values()))
        report["jev"] = {"wall_50_parallel": pct(jev_wall), "per_call": pct(per_call),
                         "top10": [(a, d.split("\n")[0][:90]) for d, a in scored[:10]],
                         "bottom5": [(a, d.split("\n")[0][:90]) for d, a in scored[-5:]]}
        print("jev", report["jev"]["wall_50_parallel"], flush=True)
    except Exception as e:  # noqa: BLE001
        report["jev"] = {"error": repr(e)[:300]}

    report["latency_ms"] = lat
    (args.out / "report.json").write_text(json.dumps(report, indent=1, default=str))
    print(json.dumps({"latency_ms": lat, "ai_filter_counts": counts}, indent=1))
    print(f"\nfull report: {args.out / 'report.json'}")


if __name__ == "__main__":
    main()
