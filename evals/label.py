"""Label eval queries with complete answer sets, using LLM judgment over a bounded candidate pool.

For each query that needs labels (synthetic queries with truth "llm_pending", and every sample query):

  1. Criteria + triage, only for sample queries that don't already carry curated criteria with
     solvable = true (strong reasoning model, one call per query). Turns the request into hard criteria
     and decides whether this corpus can satisfy them at all.
  2. Pool. Synthetic queries carry an exact structured pool ("everyone currently at Notion");
     otherwise the pool is every person or every company.
  3. Screen (cheap model). Pools larger than --direct-max are screened 10 records per call (by default
     the same full record the judge sees), one yes / maybe / no verdict each, told to say maybe when
     unsure. Only yes/maybe go on.
  4. Adjudicate (strong model). Each surviving record is graded criterion by criterion on its full
     card; it is relevant only if every criterion is met.

Every LLM answer is cached on disk, so a crashed or interrupted run resumes where it stopped:
  qrels/criteria.jsonl                    criteria + triage per sample query
  qrels/screen/<model>/<query_id>.jsonl   screener verdicts
  qrels/judgments.jsonl                   strong-model labels (same format judge.py uses)

When a set is fully labelled it is rewritten in place with relevant_ids filled and complete = true.
Synthetic templates are trimmed to their target count, dropping queries with fewer than 2 or more
than 300 matches.

Usage (from evals/):
  python label.py --sets sets/synthetic.jsonl sets/sample_people.jsonl sets/sample_companies.jsonl \\
      --people ../data/people_sf_5k.jsonl --companies ../data/companies_sf_5k.jsonl \\
      --key-file ~/query_router/open_router_key --max-usd 100
  add --dry-run to print pool sizes and the projected number of screening calls, without calling anything.
"""

import argparse
import json
import random
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from corpus import load_companies, load_people
from llm import BudgetExceeded, OpenRouter
from splits import assign_splits

HERE = Path(__file__).parent
QRELS = HERE / "qrels"
MIN_TRUTH, MAX_TRUTH = 2, 300

DEFAULT_TRIAGE_MODEL = "openai/gpt-5@medium"
# Pilot 3: this pair kept 95.6% of the judge's relevant records (each alone: 85-87%), passing ~8% on.
DEFAULT_SCREEN_MODEL = ["deepseek/deepseek-v4.1-flash-1017@off", "openai/gpt-5-nano@low"]
DEFAULT_JUDGE_MODEL = "openai/gpt-5-mini@low"

CORPUS_FACTS = """The dataset holds about 4,900 LinkedIn-style person profiles and 5,000 company records.
Every person is located in San Francisco, California, and every company is headquartered there.
Person records: name, location, headline, summary, every job (title, company, company industry and
size, dates, current or past), education (school, degree, years), some publications and certifications.
Company records: name, website, industry, type, ownership, public/ticker, HQ address, employee count,
size band, founded year, annual revenue (for about 60%), funding round count, keywords, competitors,
description."""

TRIAGE_PROMPT = """You prepare a search request for grading against a fixed dataset.

{facts}

Request (looking for {entity}s): {query}
{given}
1. List the hard criteria a matching {entity} must satisfy. Only filters that decide a match: drop
   instructions about output format, what to extract, or how to prioritise. One criterion per
   independent condition; keep "or" alternatives inside one criterion.
2. If one criterion can be checked exactly from a record's text, give it as "narrow" so code can
   cut the candidate pool before any model reads it. Use only one of:
     {{"kind": "mentions", "name": "..."}}   a specific named company or school the {entity} must have
                                            (e.g. "Lowe's", "US Naval Academy"); give its shortest
                                            distinctive name. Not for a sector or type of company.
     {{"kind": "employees", "min": N, "max": M}}   company searches only: an employee-count range
     {{"kind": "founded_after", "year": Y}}         company searches only: founded after year Y
   Otherwise use {{"kind": "all"}}. When unsure, use "all": a wrong narrowing loses true answers.
3. Decide whether any {entity} in THIS dataset could satisfy all criteria, given the facts above.
   Answer false only when a criterion is impossible here, e.g. a location outside San Francisco or
   the US West Coast for people, or HQ outside San Francisco for companies, or information the records
   never contain. Answer true if it is possible, even if rare.

Reply with JSON: {{"criteria": ["..."], "narrow": {{"kind": "all"}}, "answerable": true/false, "reason": "one sentence"}}"""

SCREEN_PROMPT = """You screen candidate records for a search engine over a fixed dataset. Judge only from each record.

For every numbered {entity} below, decide:
  yes    clearly meets all the criteria
  maybe  might meet them: the record is ambiguous, incomplete, or it is a judgment call
  no     clearly fails at least one criterion
When torn between maybe and no, answer maybe. A wrong "no" loses a true answer; a wrong "maybe" only costs a second look.

Candidates:
{cards}

Search request: {query}
Criteria:
{criteria}

Go through the candidates in order and give one verdict for each, so the list has exactly {n} entries.
Reply with JSON: {{"verdicts": ["yes" | "maybe" | "no", ...]}}"""

JUDGE_PROMPT = """You are grading one search result for a {entity} search engine that searches a fixed dataset.

The record below is the ground truth: judge only from what it says, not from what you know about the
{entity} from elsewhere. For each criterion decide:
  met      the record states it or clearly implies it (e.g. "Staff Software Engineer" implies "software engineer";
           "San Francisco, California" satisfies "located in the US")
  not_met  the record contradicts it
  unknown  the record doesn't say enough either way
Judge the substance, not keywords. A support role is not the role it supports: an executive assistant
or "VP Admin Coordinator" is not an executive, and sales enablement doesn't lead a sales team. For a
criterion about an employer's sector, judge what that employer itself does, from its description,
industry and keywords; a company that only sells to that sector, or a past employer, doesn't count.

Search request: {query}

Criteria:
{criteria}

Record:
{card}

Reply with JSON: {{"criteria": [{{"criterion": "...", "verdict": "met|not_met|unknown", "evidence": "at most 8 words from the record"}}]}}"""

SCREEN_BATCH = 10
PRECHECK_SAMPLE = 400


def load_jsonl(path) -> list[dict]:
    path = Path(path)
    return [json.loads(line) for line in open(path) if line.strip()] if path.exists() else []


def append_jsonl(path: Path, rows: list[dict], lock):
    with lock, open(path, "a") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def normalise(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower()).strip() + " "


def bullet(criteria: list[str]) -> str:
    return "\n".join(f"- {c}" for c in criteria)


class Labeller:
    def __init__(self, llm: OpenRouter | None, people: dict, companies: dict, triage_model: str, screen_model: str,
                 judge_model: str, workers: int, direct_max: int, screen_batch: int = SCREEN_BATCH,
                 screen_card: str = "full"):
        self.llm = llm
        self.records = {"person": people, "company": companies}
        # Several screen models: a record goes on to the judge if ANY of them keeps it (their misses differ).
        self.screen_models = [screen_model] if isinstance(screen_model, str) else list(screen_model)
        self.triage_model, self.screen_model, self.judge_model = triage_model, self.screen_models[0], judge_model
        self.workers = workers
        self.direct_max = direct_max
        self.max_judge = 500  # synthetic only: more screened-in records than this means "too broad", skip it
        self.screen_batch, self.screen_card = screen_batch, screen_card
        self.lock = threading.Lock()
        QRELS.mkdir(exist_ok=True)
        self.criteria_cache = {c["query_id"]: c for c in load_jsonl(QRELS / "criteria.jsonl")}
        self.judgments = {(j["query_id"], j["result_id"]): j["relevant"] for j in load_jsonl(QRELS / "judgments.jsonl")}

    # ---- stage 1: criteria and triage ----

    def triage(self, q: dict) -> dict:
        cached = self.criteria_cache.get(q["query_id"])
        if cached and "answerable" in cached:
            return cached
        given = f"Criteria supplied with the request (keep them, rephrase only if needed): {json.dumps(q['criteria'])}\n" \
            if q.get("criteria") else ""
        reply = self.llm.json_call(self.triage_model, TRIAGE_PROMPT.format(
            facts=CORPUS_FACTS, entity=q["entity_type"], query=q["query"], given=given), stage="triage")
        row = {"query_id": q["query_id"], "criteria": [str(c) for c in reply["criteria"]],
               "answerable": bool(reply["answerable"]), "reason": reply.get("reason", ""), "model": self.triage_model,
               "narrow": reply.get("narrow") if isinstance(reply.get("narrow"), dict) else {"kind": "all"}}
        append_jsonl(QRELS / "criteria.jsonl", [row], self.lock)
        self.criteria_cache[q["query_id"]] = row
        return row

    # ---- stage 2: pool ----

    def pool(self, q: dict) -> list[str]:
        spec = q.get("pool") or (self.criteria_cache.get(q["query_id"]) or {}).get("narrow") or {"kind": "all"}
        records = self.records[q["entity_type"]]
        kind = spec.get("kind", "all")
        if q["entity_type"] == "person" and kind in ("employees", "founded_after"):
            # Triage sometimes proposes a company-only narrowing for a person query; ignore it.
            kind = "all"
        if kind == "all":
            return list(records)
        if kind == "mentions":
            # Loose on purpose: the name anywhere in the card (any job, school, or description), after
            # normalising case and punctuation. Whether it's current or past is left to the judge.
            name = normalise(spec.get("name") or "")
            hits = [i for i, r in records.items() if name and name in normalise(r.card)]
            # No hit at all is more likely a spelling the triage model invented than a true empty set.
            return hits or list(records)
        if kind == "current_company":
            return [i for i, p in records.items() if spec["value"] in p.current_companies]
        if kind == "past_company":
            return [i for i, p in records.items() if spec["value"] in p.past_companies]
        if kind == "school":
            return [i for i, p in records.items() if spec["value"] in p.schools]
        if kind == "employees":
            lo, hi = spec.get("min") or 0, spec.get("max") or 10**9  # a missing bound means unbounded
            return [i for i, c in records.items() if c.employees_count is not None and lo <= c.employees_count <= hi]
        if kind == "founded_after":
            return [i for i, c in records.items() if (c.founded_year or 0) > (spec.get("year") or 0)]
        raise ValueError(f"unknown pool kind {kind!r} in {q['query_id']}")

    # ---- stage 3: screen ----

    def screen_variant(self, model: str) -> str:
        return f"{slug(model)}_b{self.screen_batch}_{self.screen_card}"

    def screen(self, q: dict, criteria: list[str], ids: list[str], model: str | None = None) -> dict[str, str]:
        """id -> "yes" | "maybe" | "no", cached per screener variant (model, batch size, card) and query."""
        model = model or self.screen_model
        variant = self.screen_variant(model)
        cache_path = QRELS / "screen" / variant / f"{q['query_id']}.jsonl"
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        verdicts = {r["id"]: r["verdict"] for r in load_jsonl(cache_path)}
        todo = [i for i in ids if i not in verdicts]
        records = self.records[q["entity_type"]]
        size = self.screen_batch
        batches = [todo[i:i + size] for i in range(0, len(todo), size)]
        card = (lambda r: r.card) if self.screen_card == "full" else (lambda r: r.screen_card)

        def run(batch):
            cards = "\n\n".join(f"[{n}] {card(records[i])}" for n, i in enumerate(batch, 1))
            try:
                reply = self.llm.json_call(model, SCREEN_PROMPT.format(
                    entity=q["entity_type"], cards=cards, query=q["query"], criteria=bullet(criteria), n=len(batch)),
                    stage=f"screen:{variant}")
            except RuntimeError as e:
                # A screener that keeps refusing a batch (gpt-5-nano sometimes does) must not block the query:
                # every record in it counts as maybe, so the judge decides.
                print(f"    screener gave up on a batch, keeping it for the judge: {e}")
                reply = {}
            # Some models reply with the bare list instead of {"verdicts": [...]}.
            listed = reply if isinstance(reply, list) else (reply.get("verdicts") or [])
            said = [str(v).strip().lower() for v in listed]
            # A missing or garbled verdict counts as maybe: losing a true answer costs more than a second look.
            rows = [{"id": i, "verdict": said[n] if n < len(said) and said[n] in ("yes", "no") else "maybe"}
                    for n, i in enumerate(batch)]
            append_jsonl(cache_path, rows, self.lock)
            return rows

        for rows in self._map(run, batches):
            verdicts.update({r["id"]: r["verdict"] for r in rows})
        return {i: verdicts[i] for i in ids if i in verdicts}

    def score(self, q: dict, criteria: list[str], ids: list[str], spec: str) -> dict[str, float]:
        """id -> score in [0, 1] from a scoring model, cached per model and query. Higher = more likely relevant.

        spec "jev:<model>" asks the decision model one yes/no question per criterion about each record and
        scores the record by its least likely criterion (all must hold). spec "rerank:<model>" scores the
        record's card against the request and criteria as one query; those scores are not probabilities.
        """
        kind, _, model = spec.partition(":")
        cache_path = QRELS / "score" / slug(spec) / f"{q['query_id']}.jsonl"
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        scores = {r["id"]: r["score"] for r in load_jsonl(cache_path)}
        todo = [i for i in ids if i not in scores]
        records = self.records[q["entity_type"]]
        stage = f"score:{slug(spec)}"

        if kind == "jev":
            questions = {f"c{n}": f"Based only on this {q['entity_type']} record, does it meet this criterion: {c}"
                         for n, c in enumerate(criteria)}

            def run(i):
                p = self.llm.decide(model, records[i].card, questions, stage)
                # A refusal counts as 0.5: unsure, not a no.
                row = {"id": i, "score": min(0.5 if v is None else float(v) for v in p.values()), "per_criterion": p}
                append_jsonl(cache_path, [row], self.lock)
                return [row]
            batches = todo
        elif kind == "rerank":
            query = f"{q['query']}\nMust meet all of:\n{bullet(criteria)}"

            def run(batch):
                got = self.llm.rerank(model, query, [records[i].card for i in batch], stage)
                rows = [{"id": i, "score": s} for i, s in zip(batch, got)]
                append_jsonl(cache_path, rows, self.lock)
                return rows
            batches = [todo[i:i + 100] for i in range(0, len(todo), 100)]
        else:
            raise ValueError(f"unknown scorer {spec!r}: use jev:<model> or rerank:<model>")

        for rows in self._map(run, batches):
            scores.update({r["id"]: r["score"] for r in rows})
        return {i: scores[i] for i in ids if i in scores}

    # ---- stage 4: adjudicate ----

    def adjudicate(self, q: dict, criteria: list[str], ids: list[str]) -> dict[str, bool]:
        records = self.records[q["entity_type"]]
        todo = [i for i in ids if (q["query_id"], i) not in self.judgments]

        def run(result_id):
            reply = self.llm.json_call(self.judge_model, JUDGE_PROMPT.format(
                entity=q["entity_type"], query=q["query"], criteria=bullet(criteria),
                card=records[result_id].card), stage="adjudicate")
            verdicts = reply.get("criteria") or []
            relevant = len(verdicts) == len(criteria) and all(v.get("verdict") == "met" for v in verdicts)
            append_jsonl(QRELS / "judgments.jsonl", [{
                "query_id": q["query_id"], "result_id": result_id, "entity_type": q["entity_type"],
                "relevant": relevant, "criteria": verdicts, "judge_model": self.judge_model,
                "judged_at": datetime.now(timezone.utc).isoformat()}], self.lock)
            return result_id, relevant

        for result_id, relevant in self._map(run, todo):
            self.judgments[(q["query_id"], result_id)] = relevant
        return {i: self.judgments[(q["query_id"], i)] for i in ids if (q["query_id"], i) in self.judgments}

    def _map(self, fn, items):
        """Run fn over items in parallel, skipping items that fail (they stay uncached and are retried next run)."""
        def safe(item):
            try:
                return fn(item)
            except BudgetExceeded:
                raise
            except Exception as e:
                print(f"    failed: {e}")
                return None
        with ThreadPoolExecutor(self.workers) as pool:
            return [r for r in pool.map(safe, items) if r is not None]

    # ---- one query, end to end ----

    def label(self, q: dict) -> dict | None:
        """Returns {"relevant_ids", "answerable", "criteria", "pool_size", "screened_in"}, or None if incomplete."""
        if q["source"] == "synthetic" or (q.get("solvable") and q.get("criteria")):
            # Synthetic queries, and sample queries already curated as solvable, come with their criteria.
            criteria, answerable = q["criteria"], True
        else:
            t = self.triage(q)
            criteria, answerable = t["criteria"], t["answerable"]
        if not answerable:
            return {"relevant_ids": [], "answerable": False, "criteria": criteria, "pool_size": 0, "screened_in": 0}
        ids = self.pool(q)
        if len(ids) > 4 * PRECHECK_SAMPLE:
            # Cheap breadth check before screening a whole pool: screen a fixed random sample with one
            # screener and extrapolate. The union of two screeners keeps ~1.3x what one keeps.
            sample = random.Random(q["query_id"]).sample(ids, PRECHECK_SAMPLE)
            verdicts = self.screen(q, criteria, sample, model=self.screen_models[0])
            if len(verdicts) < len(sample):
                return None
            estimate = sum(v != "no" for v in verdicts.values()) / len(sample) * len(ids) * 1.3
            if estimate > self.max_judge:
                return {"relevant_ids": [], "answerable": True, "criteria": criteria, "pool_size": len(ids),
                        "screened_in": round(estimate), "too_broad": True}
        if len(ids) > self.direct_max:
            # The screeners run at the same time; each has its own cache.
            with ThreadPoolExecutor(len(self.screen_models)) as pool:
                all_verdicts = list(pool.map(lambda m: self.screen(q, criteria, ids, model=m), self.screen_models))
            if any(len(v) < len(ids) for v in all_verdicts):
                return None
            kept = {i for v in all_verdicts for i in ids if v[i] != "no"}
            candidates = [i for i in ids if i in kept]
            if len(candidates) > self.max_judge:
                # So many survive screening that the answer set would almost surely pass MAX_TRUTH and the
                # query be dropped anyway (~35% of kept records were relevant in the first runs). Skip
                # the judge; the template's spares take its place.
                return {"relevant_ids": [], "answerable": True, "criteria": criteria, "pool_size": len(ids),
                        "screened_in": len(candidates), "too_broad": True}
        else:
            candidates = ids
        labels = self.adjudicate(q, criteria, candidates)
        if len(labels) < len(candidates):
            return None
        return {"relevant_ids": sorted(i for i in candidates if labels[i]), "answerable": True, "criteria": criteria,
                "pool_size": len(ids), "screened_in": len(candidates)}


def stratified_subset(queries: list[dict], n: int) -> list[dict]:
    """A fixed, even spread over query types: round-robin across types, each type in hashed-id order."""
    import hashlib
    groups = {}
    for q in sorted(queries, key=lambda q: hashlib.sha1(q["query_id"].encode()).hexdigest()):
        groups.setdefault((q.get("query_types") or [q.get("category")])[0], []).append(q)
    picked, lists = [], list(groups.values())
    while len(picked) < n and any(lists):
        for group in lists:
            if group and len(picked) < n:
                picked.append(group.pop(0))
    return picked


def needs_label(q: dict) -> bool:
    return q.get("truth") == "llm_pending" or (q["source"].startswith("sample") and not q.get("complete"))


def finalise(queries: list[dict], results: dict[str, dict], models: dict) -> list[dict]:
    """Fill labelled queries in, and trim synthetic LLM templates to their target counts."""
    kept, per_template = [], {}
    for q in queries:
        r = results.get(q["query_id"])
        if not needs_label(q) or r is None:
            kept.append(q)
            continue
        q = {**q, "relevant_ids": r["relevant_ids"], "complete": True, "truth": "llm", "criteria": r["criteria"],
             "label_stats": {"pool": r["pool_size"], "screened_in": r["screened_in"], **models}}
        if q["source"] == "synthetic" and r.get("too_broad"):
            # Hundreds of answers: no complete set, but kept as a precision-only query. run_eval judges
            # each engine's top results on demand (--judge-key-file).
            per_template[("broad", q["template"])] = per_template.get(("broad", q["template"]), 0) + 1
            if q.get("target_count") and per_template[("broad", q["template"])] > max(2, q["target_count"] // 3):
                continue
            kept.append({**q, "relevant_ids": None, "complete": False, "truth": "llm_precision", "category": "broad",
                         "criteria": r["criteria"], "label_stats": {"screened_in_estimate": r["screened_in"], **models}})
            continue
        if q["source"] == "synthetic":
            n = len(q["relevant_ids"])
            if not (MIN_TRUTH <= n <= MAX_TRUTH):
                continue
            per_template[q["template"]] = per_template.get(q["template"], 0) + 1
            if q.get("target_count") and per_template[q["template"]] > q["target_count"]:
                continue
        elif r.get("too_broad"):
            # Same as synthetic broad queries: precision-only, judged on demand at eval time.
            q = {**q, "relevant_ids": None, "complete": False, "truth": "llm_precision", "category": "broad"}
        elif not r["answerable"]:
            q["category"] = "no_answer"
        kept.append(q)
    return assign_splits(kept)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sets", nargs="+", required=True)
    parser.add_argument("--people", required=True)
    parser.add_argument("--companies", required=True)
    parser.add_argument("--key-file")
    parser.add_argument("--triage-model", default=DEFAULT_TRIAGE_MODEL)
    parser.add_argument("--screen-model", nargs="+", default=DEFAULT_SCREEN_MODEL,
                        help="one or more; a record is judged if any screener keeps it")
    parser.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--direct-max", type=int, default=60, help="pools up to this size skip screening")
    parser.add_argument("--screen-batch", type=int, default=SCREEN_BATCH, help="records per screening call")
    parser.add_argument("--screen-card", choices=["full", "short"], default="full",
                        help="full = the same record the judge sees; short = a ~180-token summary (cheaper, lower recall)")
    parser.add_argument("--stratified", type=int, help="label only this many queries, spread evenly over query types "
                        "(query_types[0] or category) and split; the rest stay unlabelled")
    parser.add_argument("--parallel-queries", type=int, default=4)
    parser.add_argument("--max-usd", type=float, help="stop once this much has been spent")
    parser.add_argument("--limit", type=int, help="label at most this many queries per set (for trying it out)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    companies = load_companies(args.companies)
    people = load_people(args.people, companies)
    llm = None if args.dry_run else OpenRouter(args.key_file, args.max_usd)
    if llm:
        llm.check_models([args.triage_model, *args.screen_model, args.judge_model])
    labeller = Labeller(llm, people, companies, args.triage_model, args.screen_model, args.judge_model,
                        args.workers, args.direct_max, args.screen_batch, args.screen_card)
    models = {"triage_model": args.triage_model, "screen_model": args.screen_model, "judge_model": args.judge_model}

    for set_path in args.sets:
        queries = load_jsonl(set_path)
        todo = [q for q in queries if needs_label(q)][:args.limit]
        if args.stratified:
            todo = stratified_subset(todo, args.stratified)
        print(f"\n{set_path}: {len(todo)} queries to label")
        if args.dry_run:
            pools = [len(labeller.pool(q)) for q in todo]
            screened = sum(n for n in pools if n > args.direct_max)
            print(f"  pool sizes: min {min(pools, default=0)}, max {max(pools, default=0)}, total {sum(pools):,}; "
                  f"{screened:,} pairs to screen ({-(-screened // args.screen_batch):,} calls, before triage)")
            continue
        results, skipped, valid = {}, set(), {}
        lock = threading.Lock()
        done = [0]

        def one(q):
            # Synthetic templates are overgenerated so some can fail the answer-size bounds; once a
            # template has its target number of usable queries, the rest aren't worth paying for.
            target = q.get("target_count")
            with lock:
                if q["source"] == "synthetic" and target and valid.get(q["template"], 0) >= target:
                    skipped.add(q["query_id"])
                    return
            r = labeller.label(q)
            with lock:
                done[0] += 1
                if r is not None:
                    results[q["query_id"]] = r
                    if MIN_TRUTH <= len(r["relevant_ids"]) <= MAX_TRUTH:
                        valid[q.get("template")] = valid.get(q.get("template"), 0) + 1
                status = "incomplete, rerun to finish" if r is None else \
                    f"too broad (~{r['screened_in']} screened in), dropped" if r.get("too_broad") else \
                    f"pool {r['pool_size']}, screened in {r['screened_in']}, relevant {len(r['relevant_ids'])}" \
                    if r["answerable"] else "unanswerable in this corpus"
                print(f"  [{done[0]}/{len(todo)}] {q['query_id']} {q['query'][:60]!r}: {status}  (spent ${llm.total_cost:.2f})",
                      flush=True)

        try:
            # A few queries at a time: within one query the calls already run --workers wide, but each
            # query has sequential steps (screen, then judge), so one at a time leaves the pipe idle.
            with ThreadPoolExecutor(args.parallel_queries) as pool:
                for f in [pool.submit(one, q) for q in todo]:
                    f.result()
        except BudgetExceeded as e:
            print(f"  stopped: {e}")
        if len(results) + len(skipped) == len(todo) and args.limit is None:
            final = finalise([q for q in queries if q["query_id"] not in skipped], results, models)
            tmp = Path(set_path).with_suffix(".tmp")
            with open(tmp, "w") as f:
                for q in final:
                    f.write(json.dumps(q) + "\n")
            tmp.replace(set_path)
            print(f"  wrote {len(final)} queries back to {set_path}")
        else:
            print(f"  {len(results)}/{len(todo)} labelled; {set_path} left unchanged until every query is labelled")
    if llm:
        print("\n" + llm.report())


if __name__ == "__main__":
    main()
