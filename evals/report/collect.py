"""Collect ranked results for the eval report: one run file per (config, set).

Each config is the running service with some query params (or the BM25 baseline). Every query is asked
for the top 20 without its entity type, so the pipeline must work out people vs companies itself; BM25 is
told the type. A run file keeps, per query, the ranked ids, latency, stage timings, route, reranker report
and a short card per result, so score.py can compute any metric and show loss cases without re-querying.

Rows already in a run file are reused (pass --fresh after a service change), so re-scoring is free.

  python evals/report/collect.py --config main --set synthetic --concurrency 8
  python evals/report/collect.py --config rerank-off --param verify=false --set multihop
  python evals/report/collect.py --config bm25 --bm25 data/people.jsonl data/companies.jsonl --set synthetic
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
EVALS = HERE.parent
SETS = {
    "synthetic": HERE / "sets" / "synthetic_v2.jsonl",  # v2 LLM labels, llm-labels branch d663d14
    "multihop": EVALS / "multihop" / "multihop.jsonl",
}
ALIASES = EVALS / "sets" / "person_aliases.json"
K = 20


def load_jsonl(path) -> list[dict]:
    path = Path(path)
    return [json.loads(line) for line in open(path) if line.strip()] if path.exists() else []


def card(r: dict) -> dict:
    d = r.get("display") or {}
    ev = [e.get("text", "")[:220] for e in (r.get("evidence") or [])[:2]]
    return {"name": d.get("name"), "title": d.get("title"), "company": d.get("company"), "evidence": ev,
            "score": r.get("score"), "breakdown": r.get("score_breakdown")}


def ask_service(endpoint: str, params: dict, q: dict) -> dict:
    url = f"{endpoint}?{urllib.parse.urlencode({'q': q['query'], 'k': K, **params})}"
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            body = json.load(resp)
        error = None
    except Exception as e:  # noqa: BLE001 - a failed query scores zero and is logged
        body, error = {}, repr(e)
    ms = (time.perf_counter() - t0) * 1000
    return {"latency_ms": round(ms, 1), "error": error, "route": body.get("route"),
            "timings": body.get("timings_ms"), "rerank": body.get("rerank"), "notes": body.get("notes"),
            "parser": (body.get("plan") or {}).get("parser"),
            "results": [{"id": str(r.get("id")), "type": r.get("type") or "person", "partial": bool(r.get("partial")),
                         **card(r)} for r in body.get("results", [])]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="config name, used in the run file name")
    ap.add_argument("--set", choices=sorted(SETS), required=True)
    ap.add_argument("--endpoint", default="http://localhost:8000/search")
    ap.add_argument("--param", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--bm25", nargs=2, metavar=("PEOPLE_JSONL", "COMPANIES_JSONL"))
    ap.add_argument("--split", choices=["train", "heldout", "all"], default="all")
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--label", default="", help="free text kept with the run, e.g. commit and settings")
    a = ap.parse_args()

    queries = load_jsonl(SETS[a.set])
    if a.split != "all":
        queries = [q for q in queries if q["split"] == a.split]
    out = HERE / "runs" / f"{a.config}.{a.set}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = {} if a.fresh else {r["query_id"]: r for r in load_jsonl(out) if not r.get("error")}
    todo = [q for q in queries if q["query_id"] not in done]
    params = dict(p.split("=", 1) for p in a.param)

    if a.bm25:
        sys.path.insert(0, str(EVALS))
        from searchers import Bm25Searcher
        bm25 = Bm25Searcher(*a.bm25)

        def run(q):
            t0 = time.perf_counter()
            hits = bm25.search(q["query"], K, q["entity_type"])
            return {"latency_ms": round((time.perf_counter() - t0) * 1000, 1), "error": None, "route": "bm25",
                    "results": [{"id": h.id, "type": h.type, "partial": False} for h in hits]}
    else:
        def run(q):
            return ask_service(a.endpoint, params, q)

    started = time.time()
    with ThreadPoolExecutor(a.concurrency) as pool:
        for q, res in zip(todo, pool.map(run, todo)):
            done[q["query_id"]] = {"query_id": q["query_id"], "query": q["query"], "split": q["split"],
                                   "config": a.config, "params": params, "label": a.label, **res}
    with open(out, "w") as f:
        for q in queries:
            if q["query_id"] in done:
                f.write(json.dumps(done[q["query_id"]]) + "\n")
    errors = sum(1 for r in done.values() if r.get("error"))
    print(f"{a.config}/{a.set}: {len(todo)} queried, {len(queries) - len(todo)} reused, {errors} errors, "
          f"{time.time() - started:.0f}s -> {out}")


if __name__ == "__main__":
    main()
