"""Score the report's run files: P@k, R@k and P@min(k,n) for k = 5, 10, 20, per set, split and slice.

Truth comes from the sets themselves (exact or complete LLM labels) except for the synthetic "broad"
queries, which are precision-only and graded with the judge's labels in qrels_broad.jsonl; for those,
P@k counts only judged results and judged@k says how much of the top k had a label.

P@k divides by k even when fewer results come back. P@min(k,n) divides the hits in the top min(k,n) by
min(k,n), so 1.0 means "as good as possible at this k" for queries with few answers. No-answer queries
get "correctly empty" instead.

Writes evals/report/results.json (every number in the report) and prints the held-out tables.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, quantiles

from collect import ALIASES, SETS, load_jsonl

HERE = Path(__file__).parent
KS = (5, 10, 20)


def ranked_ids(row: dict, entity_type: str, aliases: dict) -> list[str]:
    """Wrong-type results keep their slot but can't match; a repeated person counts once."""
    out, seen = [], set()
    for r in row["results"]:
        if r["type"] != entity_type:
            out.append(f"{r['type']}:{r['id']}")
            continue
        rid = aliases.get(r["id"], r["id"]) if entity_type == "person" else r["id"]
        out.append(rid if rid not in seen else f"repeat:{rid}")
        seen.add(rid)
    return out


def score(q: dict, row: dict, aliases: dict, judgments: dict) -> dict:
    ranked = ranked_ids(row, q["entity_type"], aliases)
    s = {"query_id": q["query_id"], "slice": q.get("category") or q.get("template"), "template": q.get("template"),
         "split": q["split"], "latency_ms": row["latency_ms"], "n_results": len(ranked)}
    if q.get("category") == "no_answer":
        s["correctly_empty"] = not any(not r["partial"] for r in row["results"])
        return s
    if q.get("truth") == "llm_precision":
        labels = judgments.get(q["query_id"], {})
        for k in KS:
            judged = [labels[i] for i in ranked[:k] if i in labels]
            s[f"P@{k}"] = sum(judged) / len(judged) if judged else None
            s[f"judged@{k}"] = len(judged) / max(1, min(k, len(ranked))) if ranked else None
        return s
    rel = set(q["relevant_ids"])
    s["n_relevant"] = len(rel)
    if not rel:
        return s
    for k in KS:
        hits = sum(1 for i in ranked[:k] if i in rel)
        m = min(k, len(rel))
        s[f"P@{k}"] = hits / k
        s[f"R@{k}"] = hits / len(rel)
        s[f"Pmin@{k}"] = sum(1 for i in ranked[:m] if i in rel) / m
        s[f"CR@{k}"] = hits / m  # capped recall
    return s


def pct(xs, p):
    return round(quantiles(xs, n=100, method="inclusive")[p - 1]) if len(xs) > 1 else (round(xs[0]) if xs else None)


def summarise(rows: list[dict]) -> dict:
    out = {"n": len(rows)}
    metrics = [f"{m}@{k}" for k in KS for m in ("P", "R", "Pmin", "CR", "judged")]
    for m in metrics:
        vals = [r[m] for r in rows if r.get(m) is not None]
        if vals:
            out[m] = round(mean(vals), 3)
    empties = [r["correctly_empty"] for r in rows if "correctly_empty" in r]
    if empties:
        out["correctly_empty"] = round(mean(empties), 3)
    lat = [r["latency_ms"] for r in rows]
    out.update({"p50_ms": pct(lat, 50), "p90_ms": pct(lat, 90), "over_1s": sum(l > 1000 for l in lat)})
    return out


def groups_for(set_name: str, q: dict) -> list[str]:
    split = q["split"]
    if set_name == "multihop":
        return [f"{split}/ALL", f"{split}/{q['template']}"]
    cat = q["category"]
    if cat == "no_answer":
        return [f"{split}/no_answer"]
    if q.get("truth") == "llm_precision":
        return [f"{split}/broad (precision only)"]
    return [f"{split}/ALL (labelled)", f"{split}/{cat}", f"{split}/{q['entity_type']}"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", nargs="+", default=["bm25", "rerank-off", "main", "rerank-2.5"])
    ap.add_argument("--judgments", default=str(HERE / "qrels_broad.jsonl"))
    a = ap.parse_args()
    aliases = json.load(open(ALIASES))
    judgments = defaultdict(dict)
    for j in load_jsonl(a.judgments):
        judgments[j["query_id"]][j["result_id"]] = bool(j["relevant"])

    results = {"summary": {}, "per_query": {}}
    for set_name, path in SETS.items():
        queries = {q["query_id"]: q for q in load_jsonl(path)}
        for config in a.configs:
            rows = load_jsonl(HERE / "runs" / f"{config}.{set_name}.jsonl")
            if not rows:
                continue
            scored = [score(queries[r["query_id"]], r, aliases, judgments) for r in rows]
            grouped = defaultdict(list)
            for s in scored:
                for g in groups_for(set_name, queries[s["query_id"]]):
                    grouped[g].append(s)
            results["summary"][f"{config}/{set_name}"] = {g: summarise(v) for g, v in sorted(grouped.items())}
            results["per_query"][f"{config}/{set_name}"] = scored
    (HERE / "results.json").write_text(json.dumps(results, indent=1))

    cols = ["P@5", "R@5", "P@10", "R@10", "Pmin@10", "P@20", "R@20", "Pmin@20"]
    for key, groups in results["summary"].items():
        print(f"\n== {key}")
        for g, s in groups.items():
            if not g.startswith("heldout/"):
                continue
            cells = " ".join(f"{s[c]:6.3f}" if c in s else "      " for c in cols)
            extra = f" empty-ok {s['correctly_empty']:.2f}" if "correctly_empty" in s else ""
            print(f"{g:40s} {s['n']:4d} {cells}{extra}")


if __name__ == "__main__":
    main()
