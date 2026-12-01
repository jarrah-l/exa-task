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

Usage:
  python ablation.py --sets sets/*.jsonl --endpoint http://localhost:8000/search
  python ablation.py --sets sets/*.jsonl --rescore        # re-score saved runs after judging
"""

import argparse
import json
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


def run_combo(combo, queries, endpoint: str, k: int, send_type: bool, runs_dir: Path) -> list[dict]:
    searcher = HttpSearcher(endpoint, send_type=send_type, extra_params={"backends": ",".join(combo)})
    timed_search(searcher, "warm up", k, "person")  # first request pays for lazy loading; don't time it
    aliases = load_aliases()
    lines = []
    for q, _ in queries:
        results, latency_ms, error = timed_search(searcher, q["query"], k, q["entity_type"])
        ranked = [graded_id(r, q["entity_type"], aliases) for r in results]
        lines.append({"query_id": q["query_id"], "query": q["query"], "entity_type": q["entity_type"],
                      "ranked": ranked, "partial": [], "latency_ms": round(latency_ms, 1), "error": error})
    with open(runs_dir / f"ablation-{combo_name(combo)}.jsonl", "w") as f:
        f.writelines(json.dumps(line) + "\n" for line in lines)
    return lines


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
        lines += ["| backends | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        for combo, r in rows.items():
            if not r:
                continue
            cells = [fmt(r["p50_ms"]), fmt(r["p95_ms"]), fmt(r["empty"], pct=True)]
            cells += [fmt(r.get(m)) for k in ks for m in (f"P@{k}", f"R@{k}")]
            if "correctly empty" in cols:
                cells.append(fmt(r.get("correctly_empty"), pct=True))
            if f"judged@{ks[0]}" in cols:
                cells.append(fmt(r.get(f"judged@{ks[0]}"), pct=True))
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
    args = parser.parse_args()

    queries = [(q, Path(path).stem) for path in args.sets for q in load_jsonl(path)]
    combos = [tuple(c.split("+")) for c in args.combos] if args.combos else COMBOS
    judgments = load_judgments(args.qrels)
    runs_dir = HERE / "runs"
    runs_dir.mkdir(exist_ok=True)
    max_k = max(args.k)

    summary = {}
    for combo in combos:
        name = combo_name(combo)
        if args.rescore:
            run_lines = load_jsonl(runs_dir / f"ablation-{name}.jsonl")
        else:
            print(f"running {name} over {len(queries)} queries...", flush=True)
            run_lines = run_combo(combo, queries, args.endpoint, max_k, args.send_type, runs_dir)
        summary[name] = summarise(queries, run_lines, args.k, judgments)
        overall = summary[name]["all queries"]
        print(f"  {name:22s} p50 {overall['p50_ms']:.0f} ms  p95 {overall['p95_ms']:.0f} ms  "
              f"errors {overall['errors']}", flush=True)

    with open(runs_dir / "ablation.summary.json", "w") as f:
        json.dump({"label": args.label, "k": args.k, "judgments": sum(len(v) for v in judgments.values()),
                   "summary": summary}, f, indent=2)
    (runs_dir / "ablation.md").write_text(markdown(summary, args.k))
    print(f"\nwrote {runs_dir / 'ablation.summary.json'} and {runs_dir / 'ablation.md'}")


if __name__ == "__main__":
    main()
