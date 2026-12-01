"""Turn the supplied sample queries into a set the corpus can actually answer.

For every original query:
  1. Assess (strong model). Compare its constraints with the corpus capability profile
     (profile_corpus.py) and keep it, rewrite it minimally, or drop it.
  2. Probe (cheap screen, then a stronger check). A kept or rewritten query must have at least
     --min-matches records that meet all its criteria. Candidates come from a keyword search over
     the same record cards the labeller grades (plus the live service if --endpoint is given).
     If nothing matches, the query goes back to step 1 with what failed, up to --attempts times,
     and is dropped after that.
  3. Replace. Each dropped query gets one replacement written from a few sampled records, in the
     same style and use case, and probed the same way, so the set keeps its size and mix.

Outputs (paths relative to evals/):
  sets/sample_people.jsonl, sets/sample_companies.jsonl   the solvable set (rewritten in place)
  sets/sample_dropped.jsonl                                originals that were dropped, with reasons
  solvability/decisions.jsonl                              one trace per original query
  solvability/report.md                                    counts, reasons and cost
Inputs default to the untouched originals in sets/original/. LLM replies are cached under
solvability/cache/, so a rerun only pays for what changed.

Usage (from evals/):
  python solvability/make_solvable.py --people $D/people_sf_5k.jsonl --companies $D/companies_sf_5k.jsonl \\
      --key-file ~/query_router/open_router_key --max-usd 40
  add --limit 10 for a pilot on the first 10 queries of each file (writes nothing to sets/).
"""

from __future__ import annotations  # the Mac runs Python 3.9

import argparse
import hashlib
import json
import random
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
from searchers import HttpSearcher, _Bm25Index  # noqa: E402

import prompts  # noqa: E402

SET_VERSION = "solvable-v1"
DEFAULT_ASSESS_MODEL = "openai/gpt-5@medium"
# The OpenRouter account enforces zero data retention, which 2.5 Flash-Lite has no endpoint for.
DEFAULT_SCREEN_MODEL = "google/gemini-3.1-flash-lite"
DEFAULT_CONFIRM_MODEL = "openai/gpt-5-mini@low"

SCREEN_BATCH = 20
PER_TERM_CANDIDATES = 15
MAX_CANDIDATES = 80
MAX_CONFIRMS = 6
# A replacement is written from records near the dropped query's topic (its last probe pool) plus
# a few random ones, so it stays close to the original use case without copying one record.
NEAR_SEEDS, RANDOM_SEEDS = 4, 2
NEAR_MISS_CARDS = 3


def load_jsonl(path) -> list[dict]:
    path = Path(path)
    return [json.loads(line) for line in path.open()] if path.exists() else []


def bullet(items) -> str:
    return "\n".join(f"- {c}" for c in items)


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


class Solver:
    def __init__(self, args, llm: OpenRouter, people: dict, companies: dict, profile: str):
        self.args, self.llm, self.profile = args, llm, profile
        self.records = {"person": people, "company": companies}
        self.cards = {"person": person_card, "company": company_card}
        self.cache = Cache(HERE / "cache" / "replies.jsonl")
        # The keyword index covers exactly the card text the judges see, so a probe can't find
        # evidence the labeller would never be shown.
        self.indexes = {}
        for entity, records in self.records.items():
            index = _Bm25Index(1.2, 0.75)
            for rid, record in records.items():
                index.add(rid, self.card(entity, rid))
            index.finish()
            self.indexes[entity] = index
        self.service = HttpSearcher(args.endpoint, send_type=True) if args.endpoint else None

    def card(self, entity: str, rid: str) -> str:
        return self.cards[entity](self.records[entity][rid])

    # ---- step 1: assess ----

    def assess(self, q: dict, feedback: str = "") -> dict:
        given = prompts.GIVEN_CRITERIA.format(criteria=json.dumps(q["criteria"])) if q.get("criteria") else ""
        prompt = prompts.ASSESS.format(profile=self.profile, entity=q["entity_type"], query=q["query"],
                                       given=given, feedback=feedback)
        reply = self.cache.call(self.llm, self.args.assess_model, prompt, "assess")
        reply["action"] = str(reply.get("action", "drop")).lower()
        if reply["action"] == "keep":
            reply["query"] = q["query"]
        return reply

    # ---- step 2: probe ----

    def candidates(self, entity: str, query: str, terms: list[str], extra: list[str] = ()) -> list[str]:
        ordered = list(extra)
        index = self.indexes[entity]
        for text in [query, *terms]:
            ordered += [rid for _, rid in index.top(text, PER_TERM_CANDIDATES)]
        if self.service:
            try:
                ordered += [r.id for r in self.service.search(query, 30, entity) if r.type == entity]
            except Exception as e:  # the service is optional; the keyword pool still works
                print(f"  service search failed: {e}", file=sys.stderr)
        seen, pool = set(), []
        for rid in ordered:
            if rid in self.records[entity] and rid not in seen:
                seen.add(rid)
                pool.append(rid)
        return pool[:MAX_CANDIDATES]

    def probe(self, entity: str, query: str, criteria: list[str], terms: list[str], extra: list[str] = (),
              need: int = 1) -> dict:
        pool = self.candidates(entity, query, terms, extra)
        yes, maybe = [], []
        for start in range(0, len(pool), SCREEN_BATCH):
            batch = pool[start:start + SCREEN_BATCH]
            cards = "\n\n".join(f"[{i + 1}]\n{self.card(entity, rid)}" for i, rid in enumerate(batch))
            reply = self.cache.call(self.llm, self.args.screen_model, prompts.SCREEN.format(
                entity=entity, cards=cards, query=query, criteria=bullet(criteria)), "screen")
            for bucket, out in (("yes", yes), ("maybe", maybe)):
                for n in reply.get(bucket) or []:
                    if isinstance(n, int) and 1 <= n <= len(batch):
                        out.append(batch[n - 1])
        # Seeds and screen "yes" first; stop as soon as enough are confirmed.
        order = [r for r in extra if r in pool] + [r for r in yes + maybe if r not in extra]
        confirmed, misses = [], Counter()
        for rid in order[:MAX_CONFIRMS]:
            reply = self.cache.call(self.llm, self.args.confirm_model, prompts.CONFIRM.format(
                query=query, criteria=bullet(criteria), card=self.card(entity, rid)), "confirm")
            verdicts = reply.get("criteria") or []
            failed = [v.get("criterion", "?") for v in verdicts if v.get("verdict") != "met"]
            if verdicts and not failed:
                confirmed.append(rid)
                if len(confirmed) >= need:
                    break
            misses.update(failed)
        near = [r for r in order if r not in confirmed] + [r for r in pool if r not in order]
        return {"pool": len(pool), "screened_in": len(set(yes + maybe)), "confirmed": confirmed,
                "misses": dict(misses), "nearest": near[:10]}

    # ---- the per-query loop ----

    def resolve(self, q: dict) -> dict:
        trace = {"query_id": q["query_id"], "entity_type": q["entity_type"], "original_query": q["query"],
                 "attempts": []}
        feedback = ""
        for _ in range(self.args.attempts):
            a = self.assess(q, feedback)
            step = {"assessment": a}
            trace["attempts"].append(step)
            if a["action"] not in ("keep", "rewrite") or not a.get("criteria") or not a.get("query"):
                trace.update(decision="drop", reason=a.get("reason", ""))
                return trace
            p = self.probe(q["entity_type"], a["query"], a["criteria"], a.get("probe_terms") or [],
                           need=self.args.min_matches)
            step["probe"] = p
            if len(p["confirmed"]) >= self.args.min_matches:
                # A "keep" whose criteria needed a retry is really a rewrite of the request.
                action = "kept" if a["action"] == "keep" and a["query"] == q["query"] else "rewritten"
                trace.update(decision=action, reason=a.get("reason", ""), final=a, probe=p)
                return trace
            near = "\n\n".join(self.card(q["entity_type"], r) for r in p["nearest"][:NEAR_MISS_CARDS])
            feedback = prompts.RETRY_FEEDBACK.format(query=a["query"], criteria=json.dumps(a["criteria"]),
                                                     n=p["pool"], misses=json.dumps(p["misses"]) if p["misses"] else "none got that far",
                                                     near=near or "(none)")
        last = trace["attempts"][-1]["assessment"]
        trace.update(decision="drop", reason=f"no record matched after {self.args.attempts} attempt(s): "
                                              f"{last.get('reason', '')}")
        return trace

    def replace(self, q: dict, trace: dict) -> dict | None:
        entity = q["entity_type"]
        ids = sorted(self.records[entity])
        # Records nearest the dropped query's topic: its last probe pool, or a keyword search if it never got probed.
        probes = [s["probe"] for s in trace.get("attempts", []) if s.get("probe")]
        near = probes[-1]["nearest"] if probes else [r for _, r in self.indexes[entity].top(q["query"], 10)]
        for round_ in range(self.args.attempts):
            rng = random.Random(f"{q['query_id']}:{round_}")
            seeds = near[round_ * NEAR_SEEDS:(round_ + 1) * NEAR_SEEDS]
            seeds = seeds + [r for r in rng.sample(ids, RANDOM_SEEDS + len(seeds)) if r not in seeds][:NEAR_SEEDS + RANDOM_SEEDS - len(seeds)]
            rng.shuffle(seeds)
            cards = "\n\n".join(f"[{i + 1}]\n{self.card(entity, rid)}" for i, rid in enumerate(seeds))
            reply = self.cache.call(self.llm, self.args.assess_model, prompts.REPLACE.format(
                entity=entity, query=q["query"], reason=trace["reason"], metadata=json.dumps(q.get("metadata") or {}),
                n=len(seeds), cards=cards), "replace")
            if not reply.get("query") or not reply.get("criteria"):
                continue
            seed_n = reply.get("seed")
            seed = [seeds[seed_n - 1]] if isinstance(seed_n, int) and 1 <= seed_n <= len(seeds) else []
            p = self.probe(entity, reply["query"], reply["criteria"], reply.get("probe_terms") or [], extra=seed,
                           need=self.args.replacement_min_matches)
            if len(p["confirmed"]) >= self.args.replacement_min_matches:
                return {"reply": reply, "probe": p}
        return None


def solvable_row(q: dict, final: dict, status: str, query_id: str, reason: str) -> dict:
    return {
        "query_id": query_id,
        "query": final["query"],
        "source": q["source"],
        "entity_type": q["entity_type"],
        "category": "sample",
        "criteria": [str(c) for c in final["criteria"]],
        "fields_used": [str(f) for f in final.get("fields_used") or []],
        "solvable": True,
        "complete": False,
        "relevant_ids": None,
        "set_version": SET_VERSION,
        "origin": {"status": status, "original_query_id": q["query_id"], "original_query": q["query"],
                   "reason": reason},
        "metadata": q.get("metadata") or {},
    }


def write_jsonl(path: Path, rows: list[dict]):
    with path.open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inputs", nargs="+",
                        default=[str(EVALS / "sets/original/sample_people.jsonl"),
                                 str(EVALS / "sets/original/sample_companies.jsonl")])
    parser.add_argument("--people", required=True)
    parser.add_argument("--companies", required=True)
    parser.add_argument("--profile", default=str(HERE / "corpus_profile.md"))
    parser.add_argument("--key-file")
    parser.add_argument("--endpoint", help="optional search service, e.g. http://localhost:8000/search, as a second candidate source")
    parser.add_argument("--assess-model", default=DEFAULT_ASSESS_MODEL)
    parser.add_argument("--screen-model", default=DEFAULT_SCREEN_MODEL)
    parser.add_argument("--confirm-model", default=DEFAULT_CONFIRM_MODEL)
    parser.add_argument("--min-matches", type=int, default=1)
    parser.add_argument("--replacement-min-matches", type=int, default=2,
                        help="replacements must match several records, so they aren't lookups of their seed record")
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--max-usd", type=float, default=40.0)
    parser.add_argument("--limit", type=int, help="pilot: only the first N queries of each input; writes no sets")
    args = parser.parse_args()

    started = time.time()
    llm = OpenRouter(args.key_file, max_usd=args.max_usd)
    llm.check_models([args.assess_model, args.screen_model, args.confirm_model])
    queries = []
    for path in args.inputs:
        rows = load_jsonl(path)
        queries += rows[:args.limit] if args.limit else rows
    print(f"{len(queries)} queries; loading corpus", flush=True)
    solver = Solver(args, llm, load_people(args.people), load_companies(args.companies), Path(args.profile).read_text())

    traces, lock = {}, threading.Lock()

    def run(q):
        try:
            t = solver.resolve(q)
            if t["decision"] == "drop":
                t["replacement"] = solver.replace(q, t)
        except BudgetExceeded:
            raise
        except Exception as e:  # keep going; the query is reported as an error and left out
            t = {"query_id": q["query_id"], "decision": "error", "reason": f"{type(e).__name__}: {e}"}
        with lock:
            traces[q["query_id"]] = t
            print(f"[{len(traces)}/{len(queries)}] {t['decision']:9s} {q['query'][:70]!r}  (${llm.total_cost:.2f})",
                  flush=True)

    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(run, queries))

    # Assemble outputs in the original order.
    kept = {"person": [], "company": []}
    replacements = {"person": [], "company": []}
    dropped = []
    rep_n = 0
    for q in queries:
        t = traces[q["query_id"]]
        if t["decision"] in ("kept", "rewritten"):
            qid = q["query_id"] if t["decision"] == "kept" else f"{q['query_id']}-r1"
            kept[q["entity_type"]].append(solvable_row(q, t["final"], t["decision"], qid, t["reason"]))
            continue
        dropped.append({**q, "reason": t["reason"], "dropped_in": SET_VERSION})
        r = t.get("replacement")
        if r:
            rep_n += 1
            reason = f"replaces a dropped query ({t['reason']}); {r['reply'].get('reason', '')}"
            replacements[q["entity_type"]].append(solvable_row(q, r["reply"], "replacement", f"rep-{rep_n:04d}", reason))

    write_jsonl(HERE / ("decisions.pilot.jsonl" if args.limit else "decisions.jsonl"),
                [traces[q["query_id"]] for q in queries])
    if not args.limit:
        write_jsonl(EVALS / "sets/sample_people.jsonl", kept["person"] + replacements["person"])
        write_jsonl(EVALS / "sets/sample_companies.jsonl", kept["company"] + replacements["company"])
        write_jsonl(EVALS / "sets/sample_dropped.jsonl", dropped)
    report = render_report(queries, traces, kept, replacements, llm, time.time() - started, args)
    (HERE / ("report.pilot.md" if args.limit else "report.md")).write_text(report)
    print(report)


def short(text: str, n: int = 160) -> str:
    return text if len(text) <= n else text[:n - 1] + "…"


def render_report(queries, traces, kept, replacements, llm, seconds, args) -> str:
    lines = [f"# Solvable sample queries ({SET_VERSION})", ""]
    lines.append(f"Models: assess `{args.assess_model}`, screen `{args.screen_model}`, confirm `{args.confirm_model}`. "
                 f"A query counts as solvable when at least {args.min_matches} record is confirmed to meet all its criteria.")
    lines += ["", "| entity | originals | kept | rewritten | dropped | replaced | errors | final set |",
              "|---|---|---|---|---|---|---|---|"]
    for entity in ("person", "company"):
        qs = [q for q in queries if q["entity_type"] == entity]
        d = Counter(traces[q["query_id"]]["decision"] for q in qs)
        lines.append(f"| {entity} | {len(qs)} | {d['kept']} | {d['rewritten']} | {d['drop']} | "
                     f"{len(replacements[entity])} | {d['error']} | {len(kept[entity]) + len(replacements[entity])} |")
    lines += ["", "## Constraint statuses across all assessments", ""]
    statuses = Counter(c.get("status") for t in traces.values() for a in t.get("attempts", [])[:1]
                       for c in a["assessment"].get("constraints") or [])
    lines += [f"- {s}: {n}" for s, n in statuses.most_common()]
    for title, decision in (("Rewritten", "rewritten"), ("Dropped", "drop"), ("Errors", "error")):
        rows = [t for t in traces.values() if t["decision"] == decision]
        if rows:
            lines += ["", f"## {title} ({len(rows)})", ""]
            for t in rows:
                final = f" → {short(t['final']['query'])!r}" if decision == "rewritten" else ""
                lines.append(f"- {short(t.get('original_query', t['query_id']))!r}{final}. {t['reason']}")
    lines += ["", "## Cost", "", "```", llm.report(), "```", "", f"Wall clock: {seconds / 60:.1f} min."]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
