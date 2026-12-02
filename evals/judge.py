"""LLM-judge the pooled results of the sample queries, so they can be scored.

How labels are made:
  1. Each query gets a list of hard criteria. The *_2 sample files ship with them; for the others
     the LLM derives them once per query and caches them in qrels/criteria.jsonl, so every
     result for a query is graded against the same rubric.
  2. Every result in the top K of any run file (the pool) that has no label yet is shown to the
     judge as a plain-text record and graded criterion by criterion: met / not_met / unknown.
  3. A result is relevant only if every criterion is "met". We grade against the corpus record,
     not the real world, so missing information counts as not met.

Labels are appended to qrels/judgments.jsonl and never re-requested, so judging is incremental:
after each new pipeline run, run this again and only the new results get judged.

Usage:
  export OPENROUTER_API_KEY=...        (or --key-file /path/to/key, or --provider openai with OPENAI_API_KEY)
  python judge.py --sets sets/sample_people.jsonl sets/sample_companies.jsonl --runs runs/*.jsonl \\
      --people /path/to/people_sf_5k.jsonl --companies /path/to/companies_sf_5k.jsonl
  add --dry-run to see what would be judged and one example prompt, without calling the API.
"""

import argparse
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from corpus import company_card, load_companies, load_people, person_card
from run_eval import load_jsonl

HERE = Path(__file__).parent
PROVIDERS = {
    "openrouter": (os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/") + "/chat/completions", "OPENROUTER_API_KEY", "openai/gpt-5-mini"),
    "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY", "gpt-5-mini"),
}

CRITERIA_PROMPT = """You turn a search request into the hard criteria a matching {entity} must satisfy.

Rules:
- Only include filters that decide whether a {entity} is a match. Drop instructions about output format,
  what to extract, or how to prioritise ("extract company name", "prioritise enterprise platforms").
- One criterion per independent condition. Keep each short and self-contained.
- Keep "or" alternatives inside a single criterion ("works in sales, sales enablement, or revenue operations").

Request: {query}

Reply with JSON: {{"criteria": ["...", "..."]}}"""

JUDGE_PROMPT = """You are grading one search result for a {entity} search engine that searches a fixed dataset.

The record below is the ground truth: judge only from what it says, not from what you know about the
{entity} from elsewhere. For each criterion decide:
  met      the record states it or clearly implies it (e.g. "Staff Software Engineer" implies "software engineer";
           "San Francisco, California" satisfies "located in the US")
  not_met  the record contradicts it
  unknown  the record doesn't say enough either way

Search request: {query}

Criteria:
{criteria}

Record:
{card}

Reply with JSON: {{"criteria": [{{"criterion": "...", "verdict": "met|not_met|unknown", "evidence": "short quote from the record"}}]}}"""


class LlmClient:
    def __init__(self, provider: str, model: str | None, key_file: str | None):
        self.url, key_env, default_model = PROVIDERS[provider]
        self.model = model or default_model
        key = Path(key_file).read_text().strip() if key_file else os.environ.get(key_env)
        if not key:
            raise SystemExit(f"no API key: set {key_env} or pass --key-file")
        self.key = key

    def json_completion(self, prompt: str, retries: int = 4) -> dict:
        body = json.dumps({"model": self.model, "messages": [{"role": "user", "content": prompt}],
                           "response_format": {"type": "json_object"}}).encode()
        for attempt in range(retries):
            try:
                request = urllib.request.Request(self.url, data=body, headers={
                    "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=120) as response:
                    content = json.load(response)["choices"][0]["message"]["content"]
                return json.loads(content)
            except Exception:
                if attempt == retries - 1:
                    raise
                time.sleep(2 ** attempt)


def append_jsonl(path: Path, row: dict, lock: threading.Lock):
    with lock, open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sets", nargs="+", required=True)
    parser.add_argument("--runs", nargs="+", required=True, help="run files whose top-K results form the pool")
    parser.add_argument("--people", required=True)
    parser.add_argument("--companies", required=True)
    parser.add_argument("--k", type=int, default=20, help="pool depth: judge the top K of each run")
    parser.add_argument("--provider", choices=list(PROVIDERS), default="openrouter")
    parser.add_argument("--model", help="judge model (default depends on provider)")
    parser.add_argument("--key-file")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int, help="judge at most this many results (for trying it out)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    qrels_dir = HERE / "qrels"
    qrels_dir.mkdir(exist_ok=True)
    criteria_path, judgments_path = qrels_dir / "criteria.jsonl", qrels_dir / "judgments.jsonl"

    queries = {q["query_id"]: q for path in args.sets for q in load_jsonl(path) if not q.get("complete")}
    records = {"person": load_people(args.people), "company": load_companies(args.companies)}
    cards = {"person": person_card, "company": company_card}

    criteria = {q_id: q["criteria"] for q_id, q in queries.items() if q.get("criteria")}
    criteria.update({c["query_id"]: c["criteria"] for c in load_jsonl(criteria_path)})
    already_judged = {(j["query_id"], j["result_id"]) for j in load_jsonl(judgments_path)}

    pool = []
    for run_path in args.runs:
        for run in load_jsonl(run_path):
            q = queries.get(run["query_id"])
            if not q:
                continue
            for result_id in run["ranked"][:args.k]:
                # Ids of the wrong entity type are prefixed ("person:123") and are irrelevant by definition.
                if result_id in records[q["entity_type"]] and (q["query_id"], result_id) not in already_judged:
                    already_judged.add((q["query_id"], result_id))
                    pool.append((q, result_id))
    pool = pool[:args.limit] if args.limit else pool
    need_criteria = sorted({q["query_id"] for q, _ in pool if q["query_id"] not in criteria})
    print(f"{len(pool)} results to judge across {len({q['query_id'] for q, _ in pool})} queries; "
          f"{len(need_criteria)} queries need criteria derived first")

    if args.dry_run:
        if pool:
            q, result_id = pool[0]
            example = criteria.get(q["query_id"], ["<derived by the LLM>"])
            print("\nexample judge prompt:\n" + JUDGE_PROMPT.format(
                entity=q["entity_type"], query=q["query"], criteria="\n".join(f"- {c}" for c in example),
                card=cards[q["entity_type"]](records[q["entity_type"]][result_id])))
        return

    llm = LlmClient(args.provider, args.model, args.key_file)
    lock = threading.Lock()

    def derive(query_id: str):
        q = queries[query_id]
        reply = llm.json_completion(CRITERIA_PROMPT.format(entity=q["entity_type"], query=q["query"]))
        criteria[query_id] = [str(c) for c in reply["criteria"]]
        append_jsonl(criteria_path, {"query_id": query_id, "criteria": criteria[query_id], "model": llm.model}, lock)

    def judge(item):
        try:
            return judge_one(item)
        except Exception as e:  # skip and report; the pair stays unjudged and is retried next run
            print(f"failed {item[0]['query_id']} / {item[1]}: {type(e).__name__}: {e}")
            return None

    def judge_one(item):
        q, result_id = item
        rubric = criteria[q["query_id"]]
        prompt = JUDGE_PROMPT.format(entity=q["entity_type"], query=q["query"],
                                     criteria="\n".join(f"- {c}" for c in rubric),
                                     card=cards[q["entity_type"]](records[q["entity_type"]][result_id]))
        verdicts = llm.json_completion(prompt)["criteria"]
        relevant = len(verdicts) == len(rubric) and all(v.get("verdict") == "met" for v in verdicts)
        append_jsonl(judgments_path, {
            "query_id": q["query_id"], "result_id": result_id, "entity_type": q["entity_type"], "relevant": relevant,
            "criteria": verdicts, "judge_model": llm.model, "judged_at": datetime.now(timezone.utc).isoformat(),
        }, lock)
        return relevant

    with ThreadPoolExecutor(args.workers) as pool_executor:
        list(pool_executor.map(derive, need_criteria))
        outcomes = [o for o in pool_executor.map(judge, pool) if o is not None]
    print(f"judged {len(outcomes)} of {len(pool)} results, {sum(outcomes)} relevant")


if __name__ == "__main__":
    main()
