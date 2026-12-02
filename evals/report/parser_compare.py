"""Compare query-parser LLMs: parse latency against end-to-end quality, everything else fixed.

For each candidate (model, OpenRouter providers, reasoning effort) this restarts the local service with
that parser, sends a few warm-up queries, then asks a fixed subset of held-out synthetic v2 queries one at
a time (so latencies don't contend). The service's own ``timings_ms.parse`` is the parse latency; the
deadlines are raised (cloud_evals.sh) so every plan lands and quality reflects the model, not the clock.
A ``raw`` candidate (LLM off: the whole query searched as text) gives the fallback results, which are what
production serves when a parse misses its deadline, so "quality at the deadline" can be computed too.

Plans are disk-cached per model, so a rerun only pays for new candidates; pass --fresh to re-query
(the latency of a cached plan is meaningless, so --fresh also needs a cleared cache).

  ./scripts/cloud_evals.sh                                  # bring the stack up once
  .venv/bin/python evals/report/parser_compare.py --n 40    # run + score -> evals/report/parser_compare.json
  .venv/bin/python evals/report/parser_compare.py --score   # score only
"""

import argparse
import json
import os
import random
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from statistics import mean

from collect import ALIASES, SETS, ask_service, load_jsonl
from score import pct, score

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
RUNS = HERE / "runs" / "parser"
OUT = HERE / "parser_compare.json"
PROD_DEADLINE_MS = 650
WARMUP = ["software engineers at Stripe", "people who studied at Stanford", "fintech startups"]

# name -> (model, providers, reasoning effort). Providers "" = OpenRouter's default routing.
CANDIDATES = {
    "raw": None,  # LLM off: the fallback plan
    "gpt-oss-120b (Cerebras, then Groq)": ("openai/gpt-oss-120b", "Cerebras,Groq", "low"),
    "gpt-oss-120b (Groq)": ("openai/gpt-oss-120b", "Groq", "low"),
    "gpt-oss-120b (Google)": ("openai/gpt-oss-120b", "google-vertex", "low"),
    "gpt-oss-20b (Groq)": ("openai/gpt-oss-20b", "Groq", "low"),
    "Llama 3.3 70B (Groq)": ("meta-llama/llama-3.3-70b-instruct", "Groq", ""),
    "Qwen3 Next 80B": ("qwen/qwen3-next-80b-a3b-instruct", "", ""),
    "Mistral Small": ("mistralai/mistral-small-2603", "", ""),
    "Gemini 3.5 Flash-Lite": ("google/gemini-3.5-flash-lite", "", "minimal"),
    "GPT-5.4 nano": ("openai/gpt-5.4-nano", "", "minimal"),
    "Claude Haiku 5.5": ("anthropic/claude-haiku-5.5", "", ""),
}


def slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-").replace("--", "-")


def subset(n: int, seed: int = 7) -> list[dict]:
    """n held-out queries with complete truth, spread round-robin across templates."""
    rows = [q for q in load_jsonl(SETS["synthetic"]) if q["split"] == "heldout"
            and q["category"] != "no_answer" and q.get("truth") != "llm_precision" and q["relevant_ids"]]
    by_t = defaultdict(list)
    for q in rows:
        by_t[q["template"]].append(q)
    rng = random.Random(seed)
    for qs in by_t.values():
        rng.shuffle(qs)
    picked, i = [], 0
    while len(picked) < n and any(by_t.values()):
        for t in sorted(by_t):
            if by_t[t] and len(picked) < n:
                picked.append(by_t[t].pop())
        i += 1
    return picked


def restart_service(spec) -> None:
    subprocess.run(["pkill", "-f", "peoplesearch serve"], check=False)
    time.sleep(2)
    env = {**os.environ, "PS_LLM_API_KEY": "injected-by-proxy", "PS_LLM_DEADLINE_MS": "8000",
           "PS_TOTAL_DEADLINE_MS": "20000"}
    if spec is None:
        env["PS_LLM_ENABLED"] = "false"
    else:
        env.update(PS_LLM_MODEL=spec[0], PS_LLM_PROVIDERS=spec[1], PS_LLM_REASONING_EFFORT=spec[2])
    log = open(ROOT / "var" / "serve.log", "a")
    subprocess.Popen([str(ROOT / ".venv/bin/peoplesearch"), "serve"], cwd=ROOT, env=env, stdout=log, stderr=log,
                     start_new_session=True)
    for _ in range(120):
        try:
            urllib.request.urlopen("http://localhost:8000/health", timeout=2)
            return
        except Exception:  # noqa: BLE001 - not up yet
            time.sleep(1)
    sys.exit("service did not come up; see var/serve.log")


def run(name: str, spec, queries: list[dict], endpoint: str) -> None:
    out = RUNS / f"{slug(name)}.jsonl"
    if out.exists():
        print(f"{name}: reusing {out.name}")
        return
    restart_service(spec)
    for w in WARMUP:
        ask_service(endpoint, {}, {"query": w})
    rows = []
    for q in queries:
        r = ask_service(endpoint, {}, q)
        rows.append({"query_id": q["query_id"], "query": q["query"], "candidate": name,
                     "parse_ms": (r.get("timings") or {}).get("parse"), **r})
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    llm = sum(r["parser"] == "llm" for r in rows)
    print(f"{name}: {llm}/{len(rows)} LLM plans, parse p50 {pct([r['parse_ms'] for r in rows if r['parse_ms']], 50)} ms")


def summarise(queries: list[dict]) -> dict:
    aliases = json.load(open(ALIASES))
    qmap = {q["query_id"]: q for q in queries}
    raw = {r["query_id"]: r for r in load_jsonl(RUNS / "raw.jsonl")}
    out = {}
    for name in CANDIDATES:
        rows = load_jsonl(RUNS / f"{slug(name)}.jsonl")
        if not rows:
            continue
        s = [score(qmap[r["query_id"]], r, aliases, {}) for r in rows]
        res = {"n": len(rows), "P@20": round(mean(x["P@20"] for x in s), 3), "R@20": round(mean(x["R@20"] for x in s), 3),
               "Pmin@20": round(mean(x["Pmin@20"] for x in s), 3), "P@10": round(mean(x["P@10"] for x in s), 3),
               "llm_plans": sum(r["parser"] == "llm" for r in rows), "errors": sum(bool(r["error"]) for r in rows)}
        if CANDIDATES[name] is not None:
            ms = [r["parse_ms"] for r in rows]
            late = [r["parse_ms"] > PROD_DEADLINE_MS for r in rows]
            # What production would serve: the fallback results wherever the parse missed the deadline.
            at_deadline = [score(qmap[r["query_id"]], raw[r["query_id"]] if lt and raw else r, aliases, {})
                           for r, lt in zip(rows, late)]
            res.update({"parse_p50": pct(ms, 50), "parse_p90": pct(ms, 90), "parse_max": round(max(ms)),
                        "deadline_miss": round(mean(late), 3),
                        "P@20_at_deadline": round(mean(x["P@20"] for x in at_deadline), 3) if raw else None})
        res["per_query"] = {r["query_id"]: {"parse_ms": r.get("parse_ms"), "P@20": x["P@20"], "parser": r["parser"]}
                            for r, x in zip(rows, s)}
        out[name] = res
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--only", nargs="*", help="candidate names to run (default: all)")
    ap.add_argument("--score", action="store_true", help="score saved runs only")
    ap.add_argument("--endpoint", default="http://localhost:8000/search")
    a = ap.parse_args()
    RUNS.mkdir(parents=True, exist_ok=True)
    queries = subset(a.n)
    if not a.score:
        for name, spec in CANDIDATES.items():
            if not a.only or name in a.only:
                run(name, spec, queries, a.endpoint)
    summary = summarise(queries)
    OUT.write_text(json.dumps({"queries": [q["query_id"] for q in queries], "candidates": summary}, indent=1))
    for name, r in summary.items():
        print(f"{name:40s} P@20 {r['P@20']:.3f}  R@20 {r['R@20']:.3f}  parse p50/p90 "
              f"{r.get('parse_p50')}/{r.get('parse_p90')}  miss {r.get('deadline_miss')}  "
              f"P@20@deadline {r.get('P@20_at_deadline')}  llm {r['llm_plans']}/{r['n']}")


if __name__ == "__main__":
    main()
