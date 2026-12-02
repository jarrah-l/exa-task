"""Second pass after labelling: rewrite or drop sample queries the labeller found too few matches for.

The first pass (make_solvable.py) can only verify literal anchors with code. Fuzzy criteria
("head of data", "works for a hedge fund") are judged only when label.py labels the set, and a
query can still end up with no answers. This script reads the judge's per-criterion verdicts for
those queries, so the cheap model sees which criterion failed and how often, and rewrites each
query once (or drops it). Rewritten queries get a new id (<original id>-r2, -r3 ...) and go back
to label.py. Dropped ones move to sets/sample_dropped.jsonl.

Usage (from evals/):
  python solvability/refine.py --key-file ~/query_router/open_router_key
      [--max-matches 0] [--ids <query_id> ...]
By default it picks every labelled (complete) sample query with at most --max-matches answers.
"""

from __future__ import annotations  # the Mac runs Python 3.9

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(HERE))

from llm import OpenRouter  # noqa: E402
from make_solvable import DEFAULT_MODEL, Cache, load_jsonl, split_profile, write_jsonl  # noqa: E402

import prompts  # noqa: E402

SET_VERSION = "solvable-v1.1"
BATCH = 8
EVIDENCE_PER_CRITERION = 3
SETS = {"person": EVALS / "sets/sample_people.jsonl", "company": EVALS / "sets/sample_companies.jsonl"}


def verdict_summary(judgments: list[dict], criteria: list[str]) -> dict:
    """Per criterion: how often the judge said met / not_met / unknown, with a few failure quotes.

    Judgments are only made on records the screener let through, so they describe the nearest
    candidates, not the whole corpus.
    """
    counts = defaultdict(Counter)
    evidence = defaultdict(list)
    for j in judgments:
        for i, v in enumerate(j.get("criteria") or []):
            # The judge echoes criteria in order; fall back to its own wording if lengths differ.
            name = criteria[i] if i < len(criteria) else v.get("criterion", f"criterion {i}")
            verdict = v.get("verdict", "unknown")
            counts[name][verdict] += 1
            if verdict != "met" and v.get("evidence") and len(evidence[name]) < EVIDENCE_PER_CRITERION:
                evidence[name].append(str(v["evidence"])[:160])
    return {"candidates_judged": len(judgments),
            "per_criterion": {c: {**counts[c], "examples_of_failure": evidence[c]} for c in criteria}}


def next_id(query_id: str) -> str:
    m = re.match(r"^(.*)-r(\d+)$", query_id)
    return f"{m.group(1)}-r{int(m.group(2)) + 1}" if m else f"{query_id}-r2"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--key-file")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--profile", default=str(HERE / "corpus_profile.compact.md"))
    parser.add_argument("--judgments", default=str(EVALS / "qrels/judgments.jsonl"))
    parser.add_argument("--max-matches", type=int, default=0)
    parser.add_argument("--ids", nargs="*", help="refine exactly these query ids instead")
    parser.add_argument("--max-usd", type=float, default=1.0)
    args = parser.parse_args()

    rows = {e: load_jsonl(p) for e, p in SETS.items()}
    if args.ids:
        wanted = set(args.ids)
        targets = [r for e in rows for r in rows[e] if r["query_id"] in wanted]
        missing = wanted - {r["query_id"] for r in targets}
        if missing:
            raise SystemExit(f"not in the sample sets: {sorted(missing)}")
    else:
        targets = [r for e in rows for r in rows[e]
                   if r.get("complete") and len(r.get("relevant_ids") or []) <= args.max_matches]
    if not targets:
        print("nothing to refine")
        return
    by_query = defaultdict(list)
    for j in load_jsonl(args.judgments):
        by_query[j["query_id"]].append(j)

    llm = OpenRouter(args.key_file, max_usd=args.max_usd)
    llm.check_models([args.model])
    cache = Cache(HERE / "cache" / "replies.jsonl")
    profiles = split_profile(Path(args.profile).read_text())

    results = {}
    for entity in ("person", "company"):
        todo = [r for r in targets if r["entity_type"] == entity]
        for start in range(0, len(todo), BATCH):
            batch = todo[start:start + BATCH]
            lines = []
            for i, r in enumerate(batch, 1):
                summary = verdict_summary(by_query[r["query_id"]], r["criteria"])
                r["_summary"] = summary
                lines.append(f"{i}. original request: {r['origin']['original_query']}\n"
                             f"   current request: {r['query']}\n   current criteria: {json.dumps(r['criteria'])}\n"
                             f"   matches found over the whole dataset: {len(r.get('relevant_ids') or [])}\n"
                             f"   judge verdicts on the nearest candidates: {json.dumps(summary)}")
            prompt = prompts.REFINE.format(entity=entity, profile=profiles[entity], types=", ".join(prompts.QUERY_TYPES),
                                           rules=prompts._RULES.format(entity=entity), requests="\n".join(lines))
            reply = cache.call(llm, args.model, prompt, "refine")
            by_n = {x.get("n"): x for x in reply.get("results") or [] if isinstance(x, dict)}
            for i, r in enumerate(batch, 1):
                results[r["query_id"]] = by_n.get(i) or {"action": "drop", "reason": "no reply for this request"}

    dropped = load_jsonl(EVALS / "sets/sample_dropped.jsonl")
    log = []
    for entity, path in SETS.items():
        out = []
        for r in rows[entity]:
            a = results.get(r["query_id"])
            if a is None:
                out.append(r)
                continue
            summary = r.pop("_summary", None)
            entry = {"query_id": r["query_id"], "query": r["query"], "matches": len(r.get("relevant_ids") or []),
                     "verdicts": summary, "decision": a}
            log.append(entry)
            if str(a.get("action")).lower() == "rewrite" and a.get("query") and a.get("criteria"):
                new = {k: v for k, v in r.items() if k not in ("relevant_ids", "complete", "truth", "label_stats")}
                new.update(query_id=next_id(r["query_id"]), query=a["query"], criteria=[str(c) for c in a["criteria"]],
                           checks=a.get("checks") or [], relevant_ids=None, complete=False, set_version=SET_VERSION,
                           query_types=[t for t in a.get("types") or r.get("query_types") or [] if t in prompts.QUERY_TYPES])
                new["origin"] = {**r["origin"], "status": "rewritten" if r["origin"]["status"] != "replacement" else "replacement",
                                 "reason": f"{r['origin']['reason']} | after labelling found {entry['matches']} matches: {a.get('reason', '')}",
                                 "previous_query_id": r["query_id"]}
                out.append(new)
            else:
                dropped.append({**r, "reason": f"labelling found {entry['matches']} matches and no answerable rewrite: "
                                              f"{a.get('reason', '')}", "dropped_in": SET_VERSION})
        write_jsonl(path, out)
    write_jsonl(EVALS / "sets/sample_dropped.jsonl", dropped)
    with (HERE / "refine_log.jsonl").open("a") as f:
        for entry in log:
            f.write(json.dumps(entry) + "\n")

    actions = Counter(str(e["decision"].get("action")).lower() for e in log)
    print(f"refined {len(log)} queries: {dict(actions)}")
    for e in log:
        d = e["decision"]
        after = f" -> {d.get('query', '')[:150]!r}" if str(d.get("action")).lower() == "rewrite" else ""
        print(f"- [{d.get('action')}] {e['query'][:110]!r}{after}\n    {d.get('reason', '')}")
    print(llm.report())


if __name__ == "__main__":
    main()
