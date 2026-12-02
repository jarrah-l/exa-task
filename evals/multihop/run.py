"""Run the multi-hop set against a running service and score it.

Writes runs/<name>.jsonl (ranked ids, plan, route, timings per query) and prints P@min(10,n), R@10 and
latency per template and split. The type is not sent: the pipeline must work out that the user wants
companies or people. Only held-out totals should be reported; diagnose on train.

Usage: python evals/multihop/run.py --endpoint http://localhost:8010/search --name pr20 [--param verify=true]
"""

import argparse
import json
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from statistics import mean, quantiles

HERE = Path(__file__).parent
K = 10


def search(endpoint: str, query: str, params: dict) -> tuple[dict, float]:
    url = f"{endpoint}?{urllib.parse.urlencode({'q': query, 'k': K, 'debug': 'false', **params})}"
    t0 = time.perf_counter()
    with urllib.request.urlopen(url, timeout=30) as r:
        body = json.load(r)
    return body, (time.perf_counter() - t0) * 1000


def score(q: dict, ranked: list[str]) -> dict:
    rel = set(q["relevant_ids"])
    top = ranked[:K]
    hits = sum(1 for i in top if i in rel)
    return {"p": hits / min(K, len(rel)), "r": hits / len(rel), "empty": not ranked}


def pct(xs, p):
    return quantiles(xs, n=100, method="inclusive")[p - 1] if len(xs) > 1 else xs[0]


def summarise(rows: list[dict]) -> dict:
    lat = [r["latency_ms"] for r in rows]
    parse = [(r["timings"] or {}).get("parse", 0) for r in rows]
    nested = [(r["timings"] or {}).get("nested", 0) for r in rows]
    return {"n": len(rows), "P@min(10,n)": round(mean(r["p"] for r in rows), 3),
            "R@10": round(mean(r["r"] for r in rows), 3), "empty": sum(r["empty"] for r in rows),
            "p50_ms": round(pct(lat, 50)), "p90_ms": round(pct(lat, 90)),
            "parse_p50": round(pct(parse, 50)), "parse_p90": round(pct(parse, 90)),
            "nested_p90": round(pct(nested, 90)),
            "llm_plans": sum(1 for r in rows if (r["plan"] or {}).get("parser") == "llm")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--set", default=str(HERE / "multihop.jsonl"))
    ap.add_argument("--param", action="append", default=[], help="extra query param, e.g. verify=true")
    ap.add_argument("--split", choices=["train", "heldout", "all"], default="all")
    a = ap.parse_args()
    params = dict(p.split("=", 1) for p in a.param)
    queries = [json.loads(l) for l in open(a.set)]
    if a.split != "all":
        queries = [q for q in queries if q["split"] == a.split]
    search(a.endpoint, "warm up", params)  # first request pays for lazy loading
    out = HERE / "runs" / f"{a.name}.jsonl"
    out.parent.mkdir(exist_ok=True)
    rows = []
    with open(out, "w") as f:
        for q in queries:
            try:
                body, ms = search(a.endpoint, q["query"], params)
                error = None
            except Exception as e:  # noqa: BLE001 - a failed query scores zero, and is logged
                body, ms, error = {"results": []}, 0.0, repr(e)
            ranked = [r["id"] for r in body.get("results", []) if r.get("type", "person") == q["entity_type"]]
            row = {"query_id": q["query_id"], "template": q["template"], "split": q["split"], "query": q["query"],
                   "latency_ms": round(ms, 1), "error": error, "ranked": ranked[:K], **score(q, ranked),
                   "route": body.get("route"), "plan": body.get("plan"), "notes": body.get("notes"),
                   "timings": body.get("timings_ms")}
            rows.append(row)
            f.write(json.dumps(row) + "\n")
    groups = defaultdict(list)
    for r in rows:
        groups[(r["split"], "ALL")].append(r)
        groups[(r["split"], r["template"])].append(r)
    report = {f"{s}/{t}": summarise(g) for (s, t), g in sorted(groups.items())}
    (HERE / "runs" / f"{a.name}.summary.json").write_text(json.dumps(report, indent=2))
    for key, s in report.items():
        print(f"{key:45s} " + "  ".join(f"{k}={v}" for k, v in s.items()))


if __name__ == "__main__":
    main()
