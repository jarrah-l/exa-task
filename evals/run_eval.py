"""Run a searcher over one or more eval sets, save the ranked results, and print P/R@K.

Examples:
  # the real service
  python run_eval.py --sets sets/synthetic.jsonl --endpoint http://localhost:8000/search --name pipeline-v1
  # the lexical baseline
  python run_eval.py --sets sets/synthetic.jsonl --bm25 /path/to/people_sf_5k.jsonl /path/to/companies_sf_5k.jsonl --name bm25
  # sample queries, scored with LLM judgments gathered so far
  python run_eval.py --sets sets/sample_people.jsonl --endpoint http://localhost:8000/search --name pipeline-v1

Outputs runs/<name>.jsonl (one line per query: ranked ids, partial ids, latency) and
runs/<name>.summary.json. judge.py reads the run files to decide what still needs labelling.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import quantiles

from metrics import capped_recall_at_k, judged_precision_at_k, mean_or_none, precision_at_k, recall_at_k
from splits import assign_splits
from searchers import Bm25Searcher, HttpSearcher, timed_search

HERE = Path(__file__).parent
DEFAULT_QRELS = HERE / "qrels" / "judgments.jsonl"
DEFAULT_ALIASES = HERE / "sets" / "person_aliases.json"


def load_jsonl(path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in open(path) if line.strip()]


def load_judgments(path) -> dict[str, dict[str, bool]]:
    """query_id -> result id -> relevant. Later lines win, so re-judging overrides."""
    judgments = defaultdict(dict)
    for j in load_jsonl(path):
        judgments[j["query_id"]][j["result_id"]] = bool(j["relevant"])
    return judgments


def dedupe_keeping_slots(ranked: list[str]) -> list[str]:
    """A second result for the same person still uses up a slot, but can't be relevant twice."""
    seen, out = set(), []
    for pid in ranked:
        out.append(pid if pid not in seen else f"repeat:{pid}")
        seen.add(pid)
    return out


def score_query(query: dict, ranked: list[str], partial: set[str], ks: list[int], judgments: dict) -> dict:
    row = {"query_id": query["query_id"], "entity_type": query["entity_type"], "category": query["category"],
           "template": query.get("template", "")}
    strict = [pid for pid in ranked if pid not in partial]

    if query["category"] == "no_answer":
        row["strict_results"] = len(strict)
        row["correctly_empty"] = len(strict) == 0
        return row

    if query.get("complete"):
        relevant = set(query["relevant_ids"])
        row["n_relevant"] = len(relevant)
        for k in ks:
            row[f"P@{k}"] = precision_at_k(ranked, relevant, k)
            row[f"R@{k}"] = recall_at_k(ranked, relevant, k)
            row[f"cappedR@{k}"] = capped_recall_at_k(ranked, relevant, k)
        return row

    # Sample query: labels are partial. Recall is relative to every relevant person found by any run so far.
    labels = judgments.get(query["query_id"], {})
    known_relevant = {pid for pid, rel in labels.items() if rel}
    row["n_known_relevant"] = len(known_relevant)
    for k in ks:
        row[f"P@{k}"], row[f"judged@{k}"] = judged_precision_at_k(ranked, labels, k)
        row[f"R@{k}"] = recall_at_k(ranked, known_relevant, k)
    return row


def summarise(rows: list[dict], ks: list[int], group_key: str) -> dict:
    groups = defaultdict(list)
    for r in rows:
        answerable = r["category"] != "no_answer"
        groups["ALL (answerable)" if answerable else "ALL (no_answer)"].append(r)
        # No-answer queries get their own metric, so keep them out of the P/R groups.
        if answerable or group_key == "category":
            groups[r[group_key]].append(r)
    summary = {}
    for name, members in sorted(groups.items()):
        s = {"queries": len(members)}
        if members[0]["category"] == "no_answer":
            s["correctly_empty"] = mean_or_none(m["correctly_empty"] for m in members)
            s["mean_strict_results"] = mean_or_none(m["strict_results"] for m in members)
        else:
            for k in ks:
                for metric in (f"P@{k}", f"R@{k}", f"cappedR@{k}", f"judged@{k}"):
                    value = mean_or_none(m.get(metric) for m in members)
                    if value is not None:
                        s[metric] = value
        summary[name] = s
    return summary


def print_table(summary: dict, ks: list[int]):
    columns = [c for k in ks for c in (f"P@{k}", f"R@{k}", f"cappedR@{k}", f"judged@{k}")]
    columns = [c for c in columns if any(c in s for s in summary.values())]
    header = f"{'group':28s} {'n':>4s} " + " ".join(f"{c:>11s}" for c in columns)
    print(header)
    print("-" * len(header))
    for name, s in summary.items():
        if "correctly_empty" in s:
            print(f"{name:28s} {s['queries']:4d}  correctly empty {s['correctly_empty']:.0%}, "
                  f"mean strict results {s['mean_strict_results']:.1f}")
            continue
        cells = " ".join(f"{s[c]:11.3f}" if c in s else f"{'':11s}" for c in columns)
        print(f"{name:28s} {s['queries']:4d} {cells}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sets", nargs="+", required=True)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--endpoint", help="search URL, e.g. http://localhost:8000/search")
    target.add_argument("--bm25", nargs=2, metavar=("PEOPLE_JSONL", "COMPANIES_JSONL"),
                        help="run the BM25 baseline over these corpus files")
    parser.add_argument("--name", required=True, help="run name, used for output files")
    parser.add_argument("--k", nargs="+", type=int, default=[5, 10, 20])
    parser.add_argument("--qrels", default=str(DEFAULT_QRELS))
    parser.add_argument("--aliases", default=str(DEFAULT_ALIASES),
                        help="duplicate person id -> canonical id, written by generate_synthetic.py")
    parser.add_argument("--drop-partial", action="store_true",
                        help="score only results the service did not flag as relaxed/partial")
    parser.add_argument("--send-type", action="store_true",
                        help="tell the service each query's entity type (&type=), instead of letting it infer")
    parser.add_argument("--split", choices=["train", "heldout", "all"], default="all",
                        help="tune on train, report heldout (see splits.py)")
    parser.add_argument("--by", choices=["category", "template", "entity_type"], default="category")
    args = parser.parse_args()

    searcher = HttpSearcher(args.endpoint, send_type=args.send_type) if args.endpoint else Bm25Searcher(*args.bm25)
    queries = assign_splits([q for path in args.sets for q in load_jsonl(path)])
    if args.split != "all":
        queries = [q for q in queries if q["split"] == args.split]
    judgments = load_judgments(args.qrels)
    aliases = json.load(open(args.aliases)) if Path(args.aliases).exists() else {}
    max_k = max(args.k)

    runs_dir = HERE / "runs"
    runs_dir.mkdir(exist_ok=True)
    rows, latencies, errors = [], [], 0
    with open(runs_dir / f"{args.name}.jsonl", "w") as run_file:
        for q in queries:
            results, latency_ms, error = timed_search(searcher, q["query"], max_k, q["entity_type"])
            errors += error is not None
            latencies.append(latency_ms)
            # Results of the wrong entity type stay in the ranking (they take up a slot) but can never be relevant.
            def key(r):
                if r.type != q["entity_type"]:
                    return f"{r.type}:{r.id}"
                return aliases.get(r.id, r.id) if r.type == "person" else r.id
            ranked = dedupe_keeping_slots([key(r) for r in results if not (args.drop_partial and r.partial)])
            partial = {key(r) for r in results if r.partial}
            run_file.write(json.dumps({"query_id": q["query_id"], "query": q["query"], "entity_type": q["entity_type"],
                                       "ranked": ranked,
                                       "partial": sorted(partial), "latency_ms": round(latency_ms, 1),
                                       "error": error}) + "\n")
            rows.append(score_query(q, ranked, partial, args.k, judgments))

    summary = summarise(rows, args.k, args.by)
    p50, p95 = (quantiles(latencies, n=20)[9], quantiles(latencies, n=20)[18]) if len(latencies) > 1 else (latencies[0],) * 2
    summary["_latency_ms"] = {"p50": round(p50, 1), "p95": round(p95, 1), "over_1s": sum(l > 1000 for l in latencies)}
    summary["_errors"] = errors
    with open(runs_dir / f"{args.name}.summary.json", "w") as f:
        json.dump({"summary": summary, "per_query": rows}, f, indent=2)

    print_table({k: v for k, v in summary.items() if not k.startswith("_")}, args.k)
    print(f"\nlatency p50 {p50:.0f} ms, p95 {p95:.0f} ms, {summary['_latency_ms']['over_1s']} queries over 1s, "
          f"{errors} errors")


if __name__ == "__main__":
    main()
