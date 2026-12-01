"""Normalise the supplied sample query files into the eval-set format.

Sample queries have no answer key. Their labels come from the LLM judge (judge.py) over
pooled results, so they're marked complete=false and scored with judged precision.

Usage:
  python prepare_samples.py --entity-type person --inputs queries_people.jsonl queries_people_2.jsonl --out sets/sample_people.jsonl
  python prepare_samples.py --entity-type company --inputs queries_companies.jsonl queries_companies_2.jsonl --out sets/sample_companies.jsonl
"""

import argparse
import json
from pathlib import Path

KEEP_METADATA = ["geography", "difficulty", "expected_answer_cardinality", "estimated_universe_size_bucket", "entity_subtype"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inputs", nargs="+", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--entity-type", choices=["person", "company"], required=True)
    args = parser.parse_args()

    rows = []
    for path in args.inputs:
        for line in open(path):
            q = json.loads(line)
            if q.get("entity_type") != args.entity_type:
                continue
            rows.append({
                "query_id": q["query_id"],
                "query": q["query"],
                "source": f"sample:{Path(path).stem}",
                "entity_type": args.entity_type,
                "category": "sample",
                # *_2 files come with explicit criteria; for the others judge.py derives them once and caches them.
                "criteria": q.get("criteria"),
                "complete": False,
                "metadata": {k: q[k] for k in KEEP_METADATA if k in q},
            })

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} {args.entity_type} queries to {args.out}")


if __name__ == "__main__":
    main()
