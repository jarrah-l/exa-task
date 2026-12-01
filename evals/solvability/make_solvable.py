"""Turn the supplied sample queries into a set the corpus can actually answer, cheaply.

  1. Classify (cheap model, 10 queries per call). Against the compact capability profile
     (profile_corpus.py --compact), each query is kept, minimally rewritten, or dropped, and gets
     plain-language criteria plus "checks": literal anchors (a place, a named company, a number
     range) that code can test.
  2. Check (code, free). Every check runs over the raw records. A query whose checked criteria no
     record passes together goes to one batched fix round with the per-criterion pass counts, is
     checked again, and is dropped if it still matches nothing.
  3. Replace (cheap model, batched). Each dropped query gets a replacement written from records
     near its topic, in the same style and use case; code confirms its seed record passes its checks.

Fuzzy criteria (roles, seniority) have no checks: the labelling pass (label.py) judges those over
the whole corpus, and any query it labels with zero matches can come back here for a rewrite.

Outputs (paths relative to evals/):
  sets/sample_people.jsonl, sets/sample_companies.jsonl   the solvable set (rewritten in place)
  sets/sample_dropped.jsonl                                originals that were dropped, with reasons
  solvability/decisions.jsonl                              one trace per original query
  solvability/report.md                                    counts, query-type coverage and cost
LLM replies are cached under solvability/cache/, so reruns only pay for what changed.

Usage (from evals/):
  python solvability/profile_corpus.py --compact --corpus person=$D/people_sf_5k.jsonl \\
      company=$D/companies_sf_5k.jsonl --out solvability/corpus_profile.compact.md
  python solvability/make_solvable.py --people $D/people_sf_5k.jsonl --companies $D/companies_sf_5k.jsonl \\
      --key-file ~/query_router/open_router_key --max-usd 5
"""

from __future__ import annotations  # the Mac runs Python 3.9

import argparse
import hashlib
import json
import random
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(HERE))

from corpus import company_card, load_companies, load_people, person_card  # noqa: E402
from llm import BudgetExceeded, OpenRouter  # noqa: E402
from searchers import _Bm25Index  # noqa: E402

import prompts  # noqa: E402

SET_VERSION = "solvable-v1"
DEFAULT_MODEL = "openai/gpt-5-mini@low"
BATCH = 10
REPLACE_BATCH = 5
NEAR_SEEDS, RANDOM_SEEDS = 3, 1
MIN_REPLACEMENT_MATCHES = 2


def load_jsonl(path) -> list[dict]:
    path = Path(path)
    return [json.loads(line) for line in path.open()] if path.exists() else []


def write_jsonl(path: Path, rows: list[dict]):
    with path.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


class Cache:
    """Append-only JSONL of LLM replies keyed by a hash of the prompt, so reruns are free."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.rows = {r["key"]: r["reply"] for r in load_jsonl(path)}

    def call(self, llm: OpenRouter, model: str, prompt: str, stage: str) -> dict:
        key = hashlib.sha256(f"{model}\n{prompt}".encode()).hexdigest()
        if key in self.rows:
            return self.rows[key]
        reply = llm.json_call(model, prompt, stage=stage)
        with self.lock:
            self.rows[key] = reply
            with self.path.open("a") as f:
                f.write(json.dumps({"key": key, "stage": stage, "model": model, "reply": reply}) + "\n")
        return reply


# ---- checks: literal anchors tested by code over the raw records ----

def field_values(record: dict, path: str) -> list:
    """All scalar values at a dotted path, descending through lists ("experience.location")."""
    values = [record]
    for part in path.split("."):
        nxt = []
        for v in values:
            if isinstance(v, dict) and part in v:
                nxt.append(v[part])
            elif isinstance(v, list):
                nxt += [x[part] for x in v if isinstance(x, dict) and part in x]
        values = []
        for v in nxt:
            values += v if isinstance(v, list) else [v]
    return [v for v in values if v not in (None, "", [], {})]


def _number(value) -> float | None:
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return None


def passes(record: dict, check: dict) -> bool:
    values = field_values(record, str(check.get("field", "")))
    if check.get("any_of"):
        needles = [str(n).lower() for n in check["any_of"] if str(n).strip()]
        return any(n in str(v).lower() for v in values for n in needles)
    low, high = check.get("min"), check.get("max")
    if low is None and high is None:
        return bool(values)
    for v in values:
        x = _number(v)
        if x is not None and (low is None or x >= low) and (high is None or x <= high):
            return True
    return False


def _by_criterion(checks) -> dict[int, list[dict]]:
    grouped = {}
    for c in checks or []:
        if isinstance(c, dict) and isinstance(c.get("criterion"), int) and c.get("field"):
            grouped.setdefault(c["criterion"], []).append(c)
    return grouped


def _normalise_indexes(grouped: dict, n_criteria: int) -> dict:
    # The model sometimes numbers criteria from 1. Only the per-criterion labels depend on it.
    if grouped and min(grouped) >= 1 and max(grouped) == n_criteria:
        return {i - 1: cs for i, cs in grouped.items()}
    return grouped


def run_checks(path: str, allowed: set[str], jobs: dict[str, dict]) -> dict[str, dict]:
    """Run many queries' checks in one streaming pass over a raw JSONL file.

    jobs: key -> {"criteria": [...], "checks": [...]}. Returns key -> per checked criterion, how
    many records pass it alone, and how many pass all of them together (None if nothing is
    checkable). Records are parsed one at a time and dropped, so memory stays flat.
    """
    grouped = {k: _normalise_indexes(_by_criterion(j.get("checks")), len(j.get("criteria") or []))
               for k, j in jobs.items()}
    passing = {k: {i: set() for i in g} for k, g in grouped.items()}
    if any(grouped.values()):
        with open(path) as f:
            for line in f:
                record = json.loads(line)
                rid = str(record.get("id") or record.get("cs_company_id") or record.get("company_id"))
                if rid not in allowed:
                    continue  # duplicates the corpus loader collapsed
                for k, g in grouped.items():
                    for i, cs in g.items():
                        if all(passes(record, c) for c in cs):
                            passing[k][i].add(rid)
    out = {}
    for k, per in passing.items():
        criteria = jobs[k].get("criteria") or []
        if not per:
            out[k] = {"checked": 0, "per_criterion": {}, "all": None}
            continue
        together = set.intersection(*per.values())
        label = lambda i: criteria[i] if 0 <= i < len(criteria) else f"criterion {i}"
        out[k] = {"checked": len(per), "per_criterion": {label(i): len(ids) for i, ids in per.items()},
                  "all": len(together), "sample": sorted(together)[:5], "_ids": together}
    return out


# ---- the pipeline ----

class Solver:
    def __init__(self, args, llm: OpenRouter, people: dict, companies: dict, profiles: dict[str, str]):
        self.args, self.llm, self.profiles = args, llm, profiles
        self.records = {"person": people, "company": companies}
        self.paths = {"person": args.people, "company": args.companies}
        self.cards = {"person": person_card, "company": company_card}
        self.cache = Cache(HERE / "cache" / "replies.jsonl")
        self.types = "; ".join(f"{k} ({v})" for k, v in prompts.QUERY_TYPES.items())
        self._indexes = {}

    def card(self, entity: str, rid: str) -> str:
        return self.cards[entity](self.records[entity][rid])

    def call(self, template: str, entity: str, requests: str, stage: str) -> dict[int, dict]:
        prompt = template.format(entity=entity, profile=self.profiles[entity], types=self.types,
                                 rules=prompts._RULES.format(entity=entity), requests=requests)
        reply = self.cache.call(self.llm, self.args.model, prompt, stage)
        return {r["n"]: r for r in reply.get("results") or [] if isinstance(r, dict) and isinstance(r.get("n"), int)}

    def classify(self, entity: str, batch: list[dict]) -> list[dict]:
        lines = []
        for i, q in enumerate(batch, 1):
            given = f"\n   supplied criteria: {json.dumps(q['criteria'])}" if q.get("criteria") else ""
            lines.append(f"{i}. {q['query']}{given}")
        replies = self.call(prompts.CLASSIFY, entity, "\n".join(lines), "classify")
        out = []
        for i, q in enumerate(batch, 1):
            r = replies.get(i) or {"action": "error", "reason": "no reply for this request"}
            r["action"] = str(r.get("action", "error")).lower()
            if r["action"] == "keep":
                r["query"] = q["query"]
            out.append(r)
        return out

    def fix(self, entity: str, items: list[tuple[dict, dict, dict]]) -> list[dict]:
        lines = []
        for i, (q, a, check) in enumerate(items, 1):
            lines.append(f"{i}. original: {q['query']}\n   current: {a['query']}\n   criteria: {json.dumps(a['criteria'])}\n"
                         f"   checks: {json.dumps(a.get('checks') or [])}\n   records passing each checked criterion alone: "
                         f"{json.dumps(check['per_criterion'])}; passing all together: 0")
        replies = self.call(prompts.FIX, entity, "\n".join(lines), "fix")
        return [replies.get(i) or {"action": "drop", "reason": "no reply for this request"} for i in range(1, len(items) + 1)]

    def near(self, entity: str, text: str, k: int) -> list[str]:
        if entity not in self._indexes:
            index = _Bm25Index(1.2, 0.75)
            for rid in self.records[entity]:
                index.add(rid, self.card(entity, rid))
            index.finish()
            self._indexes[entity] = index
        return [rid for _, rid in self._indexes[entity].top(text, k)]

    def replace(self, entity: str, items: list[tuple[dict, str]]) -> list[dict | None]:
        ids = sorted(self.records[entity])
        blocks, seeds_per = [], []
        for i, (q, why) in enumerate(items, 1):
            rng = random.Random(q["query_id"])
            seeds = self.near(entity, q["query"], NEAR_SEEDS)
            seeds += [r for r in rng.sample(ids, RANDOM_SEEDS + NEAR_SEEDS) if r not in seeds][:RANDOM_SEEDS]
            seeds_per.append(seeds)
            cards = "\n\n".join(f"  [record {j}]\n{self.card(entity, rid)}" for j, rid in enumerate(seeds, 1))
            blocks.append(f"Removed request {i}: {q['query']}\n  why removed: {why}\n"
                          f"  metadata: {json.dumps(q.get('metadata') or {})}\n  example records:\n{cards}")
        replies = self.call(prompts.REPLACE, entity, "\n\n".join(blocks), "replace")
        out = []
        for i, seeds in enumerate(seeds_per, 1):
            r = replies.get(i)
            if not r or not r.get("query") or not r.get("criteria"):
                out.append(None)
                continue
            seed_n = r.get("seed")
            seed = seeds[seed_n - 1] if isinstance(seed_n, int) and 1 <= seed_n <= len(seeds) else None
            out.append({"reply": r, "seed": seed} if seed else None)
        return out

    def check(self, entity: str, jobs: dict[str, dict]) -> dict[str, dict]:
        return run_checks(self.paths[entity], set(self.records[entity]), jobs)


def batches(items: list, size: int) -> list[list]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def solvable_row(q: dict, final: dict, status: str, query_id: str, reason: str) -> dict:
    return {
        "query_id": query_id,
        "query": final["query"],
        "source": q["source"],
        "entity_type": q["entity_type"],
        "category": "sample",
        "criteria": [str(c) for c in final["criteria"]],
        "checks": final.get("checks") or [],
        "query_types": [t for t in final.get("types") or [] if t in prompts.QUERY_TYPES],
        "solvable": True,
        "complete": False,
        "relevant_ids": None,
        "set_version": SET_VERSION,
        "origin": {"status": status, "original_query_id": q["query_id"], "original_query": q["query"],
                   "reason": reason},
        "metadata": q.get("metadata") or {},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inputs", nargs="+",
                        default=[str(EVALS / "sets/original/sample_people.jsonl"),
                                 str(EVALS / "sets/original/sample_companies.jsonl")])
    parser.add_argument("--people", required=True)
    parser.add_argument("--companies", required=True)
    parser.add_argument("--profile", default=str(HERE / "corpus_profile.compact.md"))
    parser.add_argument("--key-file")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--max-usd", type=float, default=5.0)
    parser.add_argument("--limit", type=int, help="pilot: only the first N queries of each input; writes no sets")
    args = parser.parse_args()

    started = time.time()
    llm = OpenRouter(args.key_file, max_usd=args.max_usd)
    llm.check_models([args.model])
    queries = []
    for path in args.inputs:
        rows = load_jsonl(path)
        queries += rows[:args.limit] if args.limit else rows
    profiles = split_profile(Path(args.profile).read_text())
    print(f"{len(queries)} queries; loading corpus", flush=True)
    solver = Solver(args, llm, load_people(args.people), load_companies(args.companies), profiles)
    traces = {q["query_id"]: {"query_id": q["query_id"], "entity_type": q["entity_type"],
                              "original_query": q["query"], "steps": []} for q in queries}
    pool = ThreadPoolExecutor(args.workers)

    def parallel(fn, jobs):
        return list(pool.map(lambda job: fn(*job), jobs))

    # 1. classify, batched per entity type
    jobs = [(e, b) for e in ("person", "company") for b in batches([q for q in queries if q["entity_type"] == e], BATCH)]
    for (entity, batch), results in zip(jobs, parallel(solver.classify, jobs)):
        for q, a in zip(batch, results):
            traces[q["query_id"]]["steps"].append({"classify": a})
    print(f"classified ({llm.total_cost:.2f} USD)", flush=True)

    # 2. code checks, one batched fix round for queries nothing passes
    def check_all(round_name):
        failing, pending = [], []
        for q in queries:
            t = traces[q["query_id"]]
            if "decision" in t:
                continue
            a = list(t["steps"][-1].values())[0]
            if a.get("action") not in ("keep", "rewrite") or not a.get("criteria") or not a.get("query"):
                t.update(decision="drop" if a.get("action") == "drop" else "error", reason=a.get("reason", ""))
                continue
            pending.append((q, a))
        results = {}
        for entity in ("person", "company"):
            results.update(solver.check(entity, {q["query_id"]: a for q, a in pending if q["entity_type"] == entity}))
        for q, a in pending:
            t = traces[q["query_id"]]
            check = results[q["query_id"]]
            check.pop("_ids", None)
            t["steps"][-1]["check"] = check
            if check["all"] == 0:
                failing.append((q, a, check))
            else:
                kept = a["action"] == "keep" and a["query"] == q["query"]
                t.update(decision="kept" if kept else "rewritten", reason=a.get("reason", ""), final=a)
        return failing

    failing = check_all("first")
    jobs = [(e, b) for e in ("person", "company") for b in batches([f for f in failing if f[0]["entity_type"] == e], BATCH)]
    for (entity, batch), results in zip(jobs, parallel(solver.fix, jobs)):
        for (q, _, _), a in zip(batch, results):
            a["action"] = str(a.get("action", "drop")).lower()
            traces[q["query_id"]]["steps"].append({"fix": a})
    for q, a, _ in check_all("after fix"):
        traces[q["query_id"]].update(decision="drop", reason=f"no record passes its checks after one fix: {a.get('reason', '')}")
    print(f"checked and fixed ({llm.total_cost:.2f} USD)", flush=True)

    # 3. replacements for every drop, batched
    dropped = [q for q in queries if traces[q["query_id"]]["decision"] == "drop"]
    jobs = [(e, b) for e in ("person", "company")
            for b in batches([(q, traces[q["query_id"]]["reason"]) for q in dropped if q["entity_type"] == e], REPLACE_BATCH)]
    for (entity, batch), results in zip(jobs, parallel(solver.replace, jobs)):
        for (q, _), r in zip(batch, results):
            traces[q["query_id"]]["replacement"] = r
    pool.shutdown()
    # A replacement stands if enough records pass its checks. Ones that fail get the same single
    # batched fix round as the originals, then are checked again.
    by_id = {q["query_id"]: q for q in dropped}

    def check_replacements(qids):
        failing = []
        for entity in ("person", "company"):
            reps = {qid: traces[qid]["replacement"]["reply"] for qid in qids
                    if by_id[qid]["entity_type"] == entity and traces[qid].get("replacement")}
            for qid, check in solver.check(entity, reps).items():
                r = traces[qid]["replacement"]
                check.pop("_ids", None)
                r["check"] = check
                if check["all"] is not None and check["all"] < MIN_REPLACEMENT_MATCHES:
                    failing.append(qid)
        return failing

    failing = check_replacements(list(by_id))
    with ThreadPoolExecutor(args.workers) as fix_pool:
        jobs = [(e, b) for e in ("person", "company") for b in batches(
            [(by_id[qid], traces[qid]["replacement"]["reply"], traces[qid]["replacement"]["check"])
             for qid in failing if by_id[qid]["entity_type"] == e], BATCH)]
        for (entity, batch), results in zip(jobs, fix_pool.map(lambda job: solver.fix(*job), jobs)):
            for (q, _, _), a in zip(batch, results):
                r = traces[q["query_id"]]["replacement"]
                if str(a.get("action", "drop")).lower() == "rewrite" and a.get("query") and a.get("criteria"):
                    r["first_try"] = r["reply"]
                    r["reply"] = a
                else:
                    traces[q["query_id"]]["replacement_rejected"] = r
                    traces[q["query_id"]]["replacement"] = None
    for qid in check_replacements([qid for qid in failing if traces[qid].get("replacement")]):
        traces[qid]["replacement_rejected"] = traces[qid]["replacement"]
        traces[qid]["replacement"] = None

    # assemble outputs in the original order
    final = {"person": [], "company": []}
    replacements = {"person": [], "company": []}
    dropped_rows, rep_n = [], 0
    for q in queries:
        t = traces[q["query_id"]]
        if t["decision"] in ("kept", "rewritten"):
            qid = q["query_id"] if t["decision"] == "kept" else f"{q['query_id']}-r1"
            final[q["entity_type"]].append(solvable_row(q, t["final"], t["decision"], qid, t["reason"]))
            continue
        dropped_rows.append({**q, "reason": t["reason"], "dropped_in": SET_VERSION})
        r = t.get("replacement")
        if r:
            rep_n += 1
            reason = f"replaces a dropped query ({t['reason']}); {r['reply'].get('reason', '')}"
            replacements[q["entity_type"]].append(solvable_row(q, r["reply"], "replacement", f"rep-{rep_n:04d}", reason))

    suffix = ".pilot" if args.limit else ""
    write_jsonl(HERE / f"decisions{suffix}.jsonl", [traces[q["query_id"]] for q in queries])
    if not args.limit:
        write_jsonl(EVALS / "sets/sample_people.jsonl", final["person"] + replacements["person"])
        write_jsonl(EVALS / "sets/sample_companies.jsonl", final["company"] + replacements["company"])
        write_jsonl(EVALS / "sets/sample_dropped.jsonl", dropped_rows)
    report = render_report(queries, traces, final, replacements, llm, time.time() - started, args)
    (HERE / f"report{suffix}.md").write_text(report)
    print(report)


def split_profile(text: str) -> dict[str, str]:
    """The profile has one "## <entity> records" section per entity; each prompt gets only its own."""
    sections = {}
    for block in re.split(r"(?m)^## ", text)[1:]:
        sections[block.split(" ", 1)[0]] = "## " + block.strip()
    return sections


def short(text: str, n: int = 160) -> str:
    return text if len(text) <= n else text[:n - 1] + "…"


def render_report(queries, traces, final, replacements, llm, seconds, args) -> str:
    lines = [f"# Solvable sample queries ({SET_VERSION})", "",
             f"Model `{args.model}`. Rewrites are checked by code against the raw records (literal anchors such as places, "
             "names and ranges); fuzzy criteria are verified by the labelling pass.", "",
             "| entity | originals | kept | rewritten | dropped | replaced | errors | final set |",
             "|---|---|---|---|---|---|---|---|"]
    for entity in ("person", "company"):
        qs = [q for q in queries if q["entity_type"] == entity]
        d = Counter(traces[q["query_id"]]["decision"] for q in qs)
        lines.append(f"| {entity} | {len(qs)} | {d['kept']} | {d['rewritten']} | {d['drop']} | "
                     f"{len(replacements[entity])} | {d['error']} | {len(final[entity]) + len(replacements[entity])} |")
    lines += ["", "## Query-type coverage in the final set", "", "| type | person | company |", "|---|---|---|"]
    for t in prompts.QUERY_TYPES:
        counts = [sum(t in r["query_types"] for r in final[e] + replacements[e]) for e in ("person", "company")]
        lines.append(f"| {t} | {counts[0]} | {counts[1]} |")
    for title, decision in (("Rewritten", "rewritten"), ("Dropped", "drop"), ("Errors", "error")):
        rows = [traces[q["query_id"]] for q in queries if traces[q["query_id"]]["decision"] == decision]
        if rows:
            lines += ["", f"## {title} ({len(rows)})", ""]
            for t in rows:
                after = f" → {short(t['final']['query'])!r}" if decision == "rewritten" else ""
                lines.append(f"- {short(t['original_query'])!r}{after}. {t['reason']}")
    lines += ["", "## Cost", "", "```", llm.report(), "```", "", f"Wall clock: {seconds / 60:.1f} min."]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
