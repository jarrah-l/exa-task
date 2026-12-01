"""Backend ablation: run every eval set with each combination of vector / lexical / graph enabled.

The service picks its retrieval systems per request from ``&backends=`` (e.g. ``vector,graph``), so
this only needs the running service. For each of the 7 non-empty combinations it writes the usual
run file (runs/ablation-<combo>.jsonl, which judge.py can pool) and then one summary with
latency p50/p95, P@K and R@K per query group and combination:

  runs/ablation.summary.json   everything, machine readable
  runs/ablation.md             the same as markdown tables

Query groups: each synthetic (entity type, category) slice, e.g. "synthetic person/graph", and each
sample set. Sample sets only get precision/recall once judge.py has labelled their pooled results,
so the usual sequence is: ablation -> judge (over runs/ablation-*.jsonl) -> ablation --rescore.

Raw results are cached: each combination's run file is reused for any query (same text and entity
type) it already holds without error, so a new truth set, new judge labels or new queries only
query what is missing. Pass --fresh after changing the service.

Each group also gets wins and losses: the queries where a combination beats, or loses to, all three
backends together by the most, with the top results of both.

Rerankers are a second dimension: ``--rerank none cohere/rerank-5-fast ...`` runs each combination
once per rerank model (``none`` = fused order, the baseline), passing ``&rerank=<model>`` and
``&rerank_depth=<N>``. Each run line then also records the rerank stage's own time, whether it fell
back to the fused order, and its cost, so the summary adds rerank p50/p95 ms, fallback rate and
cost per query. Rerank latency only counts calls the service did not answer from its own cache.

Usage:
  python ablation.py --sets sets/*.jsonl --endpoint http://localhost:8000/search
  python ablation.py --sets sets/*.jsonl --rescore        # re-score saved runs after judging
  python ablation.py --sets sets/*.jsonl --combos vector+lexical+graph --name rerank \\
      --rerank none cohere/rerank-5-fast mongodb/rerank-3-lite --rerank-depth 50
"""

import argparse
import json
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from statistics import quantiles

from metrics import mean_or_none
from run_eval import DEFAULT_QRELS, load_judgments, load_jsonl, score_query
from searchers import HttpSearcher, timed_search

HERE = Path(__file__).parent
BACKENDS = ("vector", "lexical", "graph")
COMBOS = [c for n in (1, 2, 3) for c in combinations(BACKENDS, n)]


def combo_name(combo: tuple[str, ...]) -> str:
    return "+".join(combo)


def variant_name(combo: tuple[str, ...], rerank: str | None, depth: int | None) -> str:
    """e.g. "vector+lexical+graph" or "vector+lexical+graph rerank=cohere/rerank-5-fast@50"."""
    name = combo_name(combo)
    return f"{name} rerank={rerank}@{depth}" if rerank else name


def run_file(runs_dir: Path, name: str) -> Path:
    return runs_dir / f"ablation-{name.replace(' rerank=', '~').replace('/', '_')}.jsonl"


def group_of(query: dict, set_name: str) -> str:
    if query.get("source") == "synthetic":
        return f"synthetic {query['entity_type']}/{query['category']}"
    return set_name


def percentile(values: list[float], pct: int) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return quantiles(values, n=100, method="inclusive")[pct - 1]


def load_aliases() -> dict[str, str]:
    """Duplicate person id -> canonical id, if the eval sets ship that map (see generate_synthetic.py)."""
    path = HERE / "sets" / "person_aliases.json"
    return json.loads(path.read_text()) if path.exists() else {}


def graded_id(result, entity_type: str, aliases: dict[str, str]) -> str:
    """Same conventions as run_eval: wrong-type results keep their slot but can never be relevant,
    and duplicate person ids count as their canonical profile."""
    if result.type != entity_type:
        return f"{result.type}:{result.id}"
    return aliases.get(result.id, result.id) if result.type == "person" else result.id


def cache_key(query: dict) -> tuple[str, str]:
    return query["query"], query["entity_type"]


def run_variant(combo, rerank: str | None, depth: int | None, queries, endpoint: str, k: int, send_type: bool,
                runs_dir: Path, fresh: bool, name: str, server_params: dict) -> list[dict]:
    path = run_file(runs_dir, name)
    cached = {} if fresh else {cache_key(line): line for line in load_jsonl(path) if not line.get("error")}
    params = {"backends": ",".join(combo)}
    if depth is not None:  # only sent for a rerank comparison, so plain ablations keep the server default
        params.update(rerank=rerank or "none", rerank_depth=depth)
    params.update(server_params)
    searcher = HttpSearcher(endpoint, send_type=send_type, extra_params=params)
    aliases = load_aliases()
    lines, misses = [], 0
    for q, _ in queries:
        hit = cached.get(cache_key(q))
        if hit is not None and hit.get("k", 0) >= k:
            lines.append({**hit, "query_id": q["query_id"]})
            continue
        if misses == 0:
            timed_search(searcher, "warm up", k, "person")  # first request pays for lazy loading; don't time it
        misses += 1
        searcher.last_meta = {}
        results, latency_ms, error = timed_search(searcher, q["query"], k, q["entity_type"])
        lines.append({"query_id": q["query_id"], "query": q["query"], "entity_type": q["entity_type"],
                      "ranked": [graded_id(r, q["entity_type"], aliases) for r in results],
                      "labels": [r.label for r in results], "partial": [], "k": k,
                      "latency_ms": round(latency_ms, 1), "error": error,
                      "stage_ms": searcher.last_meta.get("timings_ms") or {},
                      "rerank": searcher.last_meta.get("rerank")})
    # Keep cached lines for queries not in this run too, so switching sets never throws results away.
    keep = {cache_key(line): line for line in cached.values()}
    keep.update({cache_key(line): line for line in lines})
    with open(path, "w") as f:
        f.writelines(json.dumps(line) + "\n" for line in keep.values())
    print(f"  {name}: {misses} queried, {len(lines) - misses} from cache", flush=True)
    return lines


def score_rows(queries, run_lines: list[dict], ks: list[int], judgments) -> dict[str, dict]:
    """query_id -> scored row (with the run line attached), for one combination."""
    by_id = {line["query_id"]: line for line in run_lines}
    rows = {}
    for q, set_name in queries:
        line = by_id.get(q["query_id"])
        if line is None:
            continue
        row = score_query(q, line["ranked"], set(), ks, judgments)
        row.update(latency_ms=line["latency_ms"], error=line["error"], empty=not line["ranked"],
                   group=group_of(q, set_name), line=line, query=q)
        rows[q["query_id"]] = row
    return rows


def summarise(queries, run_lines: list[dict], ks: list[int], judgments) -> dict:
    # Without any labels, judged@K only reflects how often a run returned nothing; leave it out.
    metrics = ("P@{k}", "R@{k}", "judged@{k}") if judgments else ("P@{k}", "R@{k}")
    by_id = {line["query_id"]: line for line in run_lines}
    groups = defaultdict(list)
    for q, set_name in queries:
        line = by_id.get(q["query_id"])
        if line is None:
            continue
        row = score_query(q, line["ranked"], set(), ks, judgments)
        row["latency_ms"], row["error"], row["empty"] = line["latency_ms"], line["error"], not line["ranked"]
        row["rerank"] = line.get("rerank")
        groups[group_of(q, set_name)].append(row)
        if q.get("source") == "synthetic" and q["category"] != "no_answer":
            groups["synthetic (all answerable)"].append(row)
        groups["all queries"].append(row)

    out = {}
    for name, rows in sorted(groups.items()):
        latencies = [r["latency_ms"] for r in rows]
        s = {"queries": len(rows), "errors": sum(r["error"] is not None for r in rows),
             "p50_ms": percentile(latencies, 50), "p95_ms": percentile(latencies, 95),
             "over_1s": sum(v > 1000 for v in latencies),
             "empty": mean_or_none(r["empty"] for r in rows)}
        s.update(rerank_stats(rows))
        no_answer = [r for r in rows if r["category"] == "no_answer"]
        if no_answer:
            s["correctly_empty"] = mean_or_none(r["correctly_empty"] for r in no_answer)
        for k in ks:
            for metric in (m.format(k=k) for m in metrics):
                value = mean_or_none(r.get(metric) for r in rows)
                if value is not None:
                    s[metric] = value
        out[name] = s
    return out


def rerank_stats(rows: list[dict]) -> dict:
    """Rerank stage time (calls the service actually made, not its cache hits), fallbacks and cost."""
    reranked = [r["rerank"] for r in rows if r.get("rerank") and r["rerank"].get("model")]
    if not reranked:
        return {}
    live = [x["ms"] for x in reranked if not x.get("cached") and x.get("ms") is not None]
    return {"rerank_p50_ms": percentile(live, 50), "rerank_p95_ms": percentile(live, 95), "rerank_timed": len(live),
            "rerank_fallback": mean_or_none(bool(x.get("fallback")) for x in reranked),
            "rerank_docs": mean_or_none(x.get("docs") for x in reranked),
            "cost_per_query_usd": mean_or_none(x.get("cost_usd") for x in reranked if x.get("cost_usd") is not None)}


REFERENCE = "vector+lexical+graph"


def relevant_ids(query: dict, judgments: dict) -> set[str]:
    if query.get("complete"):
        return set(query["relevant_ids"])
    return {rid for rid, rel in judgments.get(query["query_id"], {}).items() if rel}


def top_results(row: dict, relevant: set[str], n: int = 3) -> list[str]:
    line = row["line"]
    labels = line.get("labels") or [""] * len(line["ranked"])
    return [("✓ " if rid in relevant else "✗ " if relevant else "") + (label or rid)
            for rid, label in list(zip(line["ranked"], labels))[:n]]


def examples(per_combo: dict[str, dict], judgments, k: int, n: int = 3) -> dict:
    """Per group and combination: the queries it wins and loses by most against all three backends."""
    if REFERENCE not in per_combo:
        return {}
    metric = f"R@{k}"
    ref = per_combo[REFERENCE]
    out = defaultdict(dict)
    for combo, rows in per_combo.items():
        if combo == REFERENCE:
            continue
        deltas = defaultdict(list)
        for qid, row in rows.items():
            other = ref.get(qid)
            if other is None or row.get(metric) is None or other.get(metric) is None:
                continue
            deltas[row["group"]].append((row[metric] - other[metric], row, other))
        for group, items in deltas.items():
            items.sort(key=lambda x: x[0])

            def show(delta, row, other):
                relevant = relevant_ids(row["query"], judgments)
                return {"query": row["query"]["query"], "delta": round(delta, 3),
                        combo: round(row[metric], 3), REFERENCE: round(other[metric], 3),
                        "top_" + combo: top_results(row, relevant), "top_" + REFERENCE: top_results(other, relevant)}

            out[group][combo] = {"metric": metric,
                                 "wins": [show(*x) for x in reversed(items[-n:]) if x[0] > 0],
                                 "losses": [show(*x) for x in items[:n] if x[0] < 0]}
    return dict(out)


def examples_markdown(ex: dict) -> str:
    lines = ["# Wins and losses against all three backends", ""]
    for group in sorted(ex):
        lines += [f"## {group}", ""]
        for combo, e in ex[group].items():
            if not (e["wins"] or e["losses"]):
                continue
            lines.append(f"### {combo} ({e['metric']})")
            for kind in ("wins", "losses"):
                for item in e[kind][:2]:
                    lines.append(f"- **{kind[:-1]}** {item['delta']:+.2f}: \"{item['query']}\"  ")
                    lines.append(f"  {combo}: {'; '.join(item['top_' + combo]) or '(nothing)'}  ")
                    lines.append(f"  all three: {'; '.join(item['top_' + REFERENCE]) or '(nothing)'}")
            lines.append("")
    return "\n".join(lines)


def fmt(value, pct=False) -> str:
    if value is None:
        return "–"
    return f"{value:.0%}" if pct else (f"{value:.0f}" if value >= 10 else f"{value:.2f}")


def markdown(summary: dict, ks: list[int]) -> str:
    groups = sorted({g for per_combo in summary.values() for g in per_combo},
                    key=lambda g: (g == "all queries", g))
    lines = ["# Backend ablation", ""]
    for group in groups:
        rows = {c: summary[c].get(group) for c in summary}
        sample = next(r for r in rows.values() if r)
        lines += [f"## {group} ({sample['queries']} queries)", ""]
        cols = ["p50 ms", "p95 ms", "empty"] + [m for k in ks for m in (f"P@{k}", f"R@{k}")]
        if any("correctly_empty" in r for r in rows.values() if r):
            cols.append("correctly empty")
        if any(f"judged@{ks[0]}" in r for r in rows.values() if r):
            cols.append(f"judged@{ks[0]}")
        reranks = any("rerank_p50_ms" in r for r in rows.values() if r)
        if reranks:
            cols += ["rerank p50 ms", "rerank p95 ms", "fallback", "$/query"]
        lines += ["| variant | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        for combo, r in rows.items():
            if not r:
                continue
            cells = [fmt(r["p50_ms"]), fmt(r["p95_ms"]), fmt(r["empty"], pct=True)]
            cells += [fmt(r.get(m)) for k in ks for m in (f"P@{k}", f"R@{k}")]
            if "correctly empty" in cols:
                cells.append(fmt(r.get("correctly_empty"), pct=True))
            if f"judged@{ks[0]}" in cols:
                cells.append(fmt(r.get(f"judged@{ks[0]}"), pct=True))
            if reranks:
                cost = r.get("cost_per_query_usd")
                cells += [fmt(r.get("rerank_p50_ms")), fmt(r.get("rerank_p95_ms")), fmt(r.get("rerank_fallback"), pct=True),
                          "–" if cost is None else f"{cost:.5f}"]
            lines.append(f"| {combo} | " + " | ".join(cells) + " |")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sets", nargs="+", required=True)
    parser.add_argument("--endpoint", default="http://localhost:8000/search")
    parser.add_argument("--rescore", action="store_true", help="re-score saved runs instead of querying the service")
    parser.add_argument("--combos", nargs="+", help="only these, e.g. graph vector+graph (default: all 7)")
    parser.add_argument("--k", nargs="+", type=int, default=[10])
    parser.add_argument("--qrels", default=str(DEFAULT_QRELS))
    parser.add_argument("--send-type", action="store_true", help="pass each query's entity type (&type=)")
    parser.add_argument("--label", default="", help="free text stored in the summary, e.g. the embedder used")
    parser.add_argument("--fresh", action="store_true", help="ignore cached results and query everything again")
    parser.add_argument("--rerank", nargs="+", help="rerank models to compare, 'none' for the fused order "
                        "(default: don't send rerank parameters at all)")
    parser.add_argument("--rerank-depth", type=int, default=50, help="candidates the reranker sees (with --rerank)")
    parser.add_argument("--rerank-weight", type=float, help="share of the score from the reranker (server default if unset)")
    parser.add_argument("--rerank-chars", type=int, help="cut each card the reranker reads to this many characters")
    parser.add_argument("--deadline-ms", type=int, help="request budget sent to the service; set it high to measure "
                        "rerank quality without timeouts (the rerank time is still recorded)")
    parser.add_argument("--name", default="ablation", help="output files are runs/<name>.summary.json and .md")
    args = parser.parse_args()

    queries = [(q, Path(path).stem) for path in args.sets for q in load_jsonl(path)]
    combos = [tuple(c.split("+")) for c in args.combos] if args.combos else COMBOS
    judgments = load_judgments(args.qrels)
    runs_dir = HERE / "runs"
    runs_dir.mkdir(exist_ok=True)
    max_k = max(args.k)

    reranks = [None if m == "none" else m for m in args.rerank] if args.rerank else [None]
    depth = args.rerank_depth if args.rerank else None
    variants = [(combo, rerank) for combo in combos for rerank in reranks]
    server_params = {key: value for key, value in (("rerank_weight", args.rerank_weight),
                                                    ("rerank_chars", args.rerank_chars),
                                                    ("deadline_ms", args.deadline_ms)) if value is not None}

    summary, per_combo = {}, {}
    started = time.perf_counter()
    for combo, rerank in variants:
        name = variant_name(combo, rerank, depth)
        if rerank and args.rerank_weight is not None:
            name += f" w{args.rerank_weight:g}"
        if rerank and args.rerank_chars is not None:
            name += f" c{args.rerank_chars}"
        if args.rescore:
            saved = {cache_key(line): line for line in load_jsonl(run_file(runs_dir, name))}
            run_lines = [{**saved[cache_key(q)], "query_id": q["query_id"]} for q, _ in queries if cache_key(q) in saved]
        else:
            print(f"running {name} over {len(queries)} queries...", flush=True)
            run_lines = run_variant(combo, rerank, depth, queries, args.endpoint, max_k, args.send_type, runs_dir,
                                    args.fresh, name, server_params)
        summary[name] = summarise(queries, run_lines, args.k, judgments)
        per_combo[name] = score_rows(queries, run_lines, args.k, judgments)
        overall = summary[name]["all queries"]
        print(f"  {name:22s} p50 {overall['p50_ms']:.0f} ms  p95 {overall['p95_ms']:.0f} ms  "
              f"errors {overall['errors']}"
              + (f"  rerank p50 {fmt(overall.get('rerank_p50_ms'))} ms" if "rerank_p50_ms" in overall else ""),
              flush=True)

    ex = examples(per_combo, judgments, min(args.k))
    with open(runs_dir / f"{args.name}.summary.json", "w") as f:
        json.dump({"label": args.label, "k": args.k, "judgments": sum(len(v) for v in judgments.values()),
                   "seconds": round(time.perf_counter() - started, 1), "summary": summary, "examples": ex}, f, indent=2)
    (runs_dir / f"{args.name}.md").write_text(markdown(summary, args.k) + "\n" + examples_markdown(ex))
    print(f"took {time.perf_counter() - started:.0f}s")
    print(f"\nwrote {runs_dir / (args.name + '.summary.json')} and {runs_dir / (args.name + '.md')}")


if __name__ == "__main__":
    main()
