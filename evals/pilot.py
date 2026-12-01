"""Pilot for label.py: pick the screener model and project the full run's cost before spending it.

For about 18 queries (synthetic semantic ones plus sample people and company queries that triage
says are answerable), it builds 80 candidates each: the 40 best BM25 matches (where the true answers
mostly are) plus 40 random records from the pool (to see how much the screener lets through).
The strong judge labels all of them, which is the reference. Each screener model then screens the
same candidates, and we report:

  recall     share of the judge's relevant records that the screener kept (yes or maybe).
             Anything it drops is lost from the final labels, so this is the number that matters.
  keep rate  share of the random half it kept: roughly the share of a full pool that goes on to
             the judge, which drives cost.

Scoring screeners (--score-models: Jev decision model, rerankers) return a number per record rather
than yes/no, so for them we report the keep rate at the threshold that keeps 100%, 98% and 95% of the
judge's relevant records. That threshold would then be fixed for the full run.

The judge's labels are written to qrels/judgments.jsonl, so the full run reuses them.

Usage (from evals/):
  python pilot.py --people ../data/people_sf_5k.jsonl --companies ../data/companies_sf_5k.jsonl \\
      --key-file ~/query_router/open_router_key --max-usd 5
"""

import argparse
import random
import time
from pathlib import Path

from corpus import load_companies, load_people
from label import DEFAULT_JUDGE_MODEL, DEFAULT_TRIAGE_MODEL, SCREEN_BATCH, Labeller, load_jsonl, needs_label, slug
from llm import BudgetExceeded, OpenRouter
from searchers import _Bm25Index

HERE = Path(__file__).parent
# Cheap chat screeners from the Dec 2026 OpenRouter price list, plus gpt-5-mini@minimal as a quality reference.
DEFAULT_SCREENERS = ["openai/gpt-oss-120b", "openai/gpt-5-nano@low", "deepseek/deepseek-v4.1-flash-1017",
                     "qwen/qwen3.7-flash", "openai/gpt-5-mini@minimal"]
# Scorers are off by default: the engine's verifier uses Jev and these rerankers, and truth built with
# the same models would be biased toward it. Pass --score-models only to compare, never to label.
DEFAULT_SCORERS = []
RECALL_TARGETS = (1.0, 0.98, 0.95)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--people", required=True)
    parser.add_argument("--companies", required=True)
    parser.add_argument("--key-file")
    parser.add_argument("--screen-models", nargs="+", default=DEFAULT_SCREENERS)
    parser.add_argument("--score-models", nargs="*", default=DEFAULT_SCORERS,
                        help="scoring screeners: jev:<model> or rerank:<model>; pass none to skip")
    parser.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    parser.add_argument("--triage-model", default=DEFAULT_TRIAGE_MODEL)
    parser.add_argument("--per-group", type=int, default=6, help="queries from each of: synthetic, sample people, sample companies")
    parser.add_argument("--candidates", type=int, default=80)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--screen-batch", type=int, default=SCREEN_BATCH)
    parser.add_argument("--screen-card", choices=["full", "short"], default="full")
    parser.add_argument("--show-misses", type=int, default=8, help="print this many relevant records the best screener dropped")
    parser.add_argument("--max-usd", type=float, default=5.0)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    companies = load_companies(args.companies)
    people = load_people(args.people, companies)
    llm = OpenRouter(args.key_file, args.max_usd)
    pricing = llm.check_models([args.triage_model, args.judge_model, *args.screen_models, *args.score_models])
    print("models found; list prices per 1M tokens (in / out):")
    for model, (p_in, p_out) in pricing.items():
        print(f"  {model:40s} ${p_in * 1e6:6.3f} / ${p_out * 1e6:6.3f}")
    labeller = Labeller(llm, people, companies, args.triage_model, args.screen_models[0], args.judge_model,
                        args.workers, direct_max=0, screen_batch=args.screen_batch, screen_card=args.screen_card)

    bm25 = {"person": _Bm25Index(1.2, 0.75), "company": _Bm25Index(1.2, 0.75)}
    for entity, records in (("person", people), ("company", companies)):
        for i, r in records.items():
            bm25[entity].add(i, r.card)
        bm25[entity].finish()

    # ---- choose pilot queries ----
    synthetic = [q for q in load_jsonl(HERE / "sets" / "synthetic.jsonl") if needs_label(q)]
    groups = {
        "synthetic": [q for q in synthetic if (q.get("pool") or {}).get("kind") == "all"],
        "sample people": [q for q in load_jsonl(HERE / "sets" / "sample_people.jsonl") if needs_label(q)],
        "sample companies": [q for q in load_jsonl(HERE / "sets" / "sample_companies.jsonl") if needs_label(q)],
    }
    chosen, unanswerable, triaged = [], 0, 0
    for name, qs in groups.items():
        rng.shuffle(qs)
        picked = 0
        for q in qs:
            if picked >= args.per_group:
                break
            if q["source"] == "synthetic" or (q.get("solvable") and q.get("criteria")):
                criteria = q["criteria"]  # curated criteria: no triage needed
            else:
                t = labeller.triage(q)
                triaged += 1
                if not t["answerable"]:
                    unanswerable += 1
                    continue
                criteria = t["criteria"]
            chosen.append((name, q, criteria))
            picked += 1
    print(f"\ntriaged {triaged} sample queries: {unanswerable} unanswerable in this corpus "
          f"({unanswerable / max(triaged, 1):.0%}); piloting {len(chosen)} queries")

    # ---- candidates and reference labels ----
    half = args.candidates // 2
    pilot = []
    for name, q, criteria in chosen:
        pool = labeller.pool(q)
        if len(pool) < len(labeller.records[q["entity_type"]]):
            print(f"  narrowed {q['query_id'][:8]} to {len(pool)} records: {q['query'][:70]!r}")
        pool_set = set(pool)
        top = [i for _, i in bm25[q["entity_type"]].top(q["query"] + " " + " ".join(criteria), half * 3) if i in pool_set][:half]
        rest = [i for i in pool if i not in set(top)]
        rand = rng.sample(rest, min(half, len(rest)))
        pilot.append((name, q, criteria, top, rand))
    started = time.time()
    try:
        for name, q, criteria, top, rand in pilot:
            labeller.adjudicate(q, criteria, top + rand)
        print(f"judge labelled {sum(len(t) + len(r) for *_, t, r in pilot)} candidates in {time.time() - started:.0f}s")

        # ---- each screener against the reference ----
        rows, misses = [], {}
        for model in args.screen_models:
            started = time.time()
            kept_rel = total_rel = kept_rand = n_rand = missed_queries = 0
            misses[model] = []
            for name, q, criteria, top, rand in pilot:
                verdicts = labeller.screen(q, criteria, top + rand, model=model)
                relevant = {i for i in top + rand if labeller.judgments.get((q["query_id"], i))}
                kept = {i for i, v in verdicts.items() if v != "no"}
                kept_rel += len(relevant & kept)
                total_rel += len(relevant)
                missed_queries += bool(relevant - kept)
                misses[model] += [(q, criteria, i) for i in relevant - kept]
                kept_rand += len(kept & set(rand))
                n_rand += len(rand)
            pairs = sum(len(t) + len(r) for *_, t, r in pilot)
            stage = f"screen:{labeller.screen_variant(model)}"
            rows.append((model, kept_rel / max(total_rel, 1), missed_queries, kept_rand / max(n_rand, 1),
                         llm.cost[stage] / pairs * 1000, (time.time() - started) / max(llm.calls[stage], 1)))

        # ---- scoring screeners: keep rate at a threshold chosen for recall ----
        score_rows = []
        for spec in args.score_models:
            started = time.time()
            rel_scores, rand_scores = [], []
            try:
                for name, q, criteria, top, rand in pilot:
                    s = labeller.score(q, criteria, top + rand, spec)
                    rel_scores += [s[i] for i in top + rand if i in s and labeller.judgments.get((q["query_id"], i))]
                    rand_scores += [s[i] for i in rand if i in s]
            except RuntimeError as e:  # an unavailable model shouldn't sink the rest of the pilot
                print(f"{spec}: failed, skipped ({e})")
                continue
            pairs = sum(len(t) + len(r) for *_, t, r in pilot)
            per_k = llm.cost[f"score:{slug(spec)}"] / pairs * 1000
            at = []
            for target in RECALL_TARGETS:
                # Highest threshold that still keeps `target` of the relevant records.
                ranked = sorted(rel_scores, reverse=True)
                threshold = ranked[max(0, int(round(target * len(ranked))) - 1)] if ranked else 0.0
                at.append((target, threshold, sum(x >= threshold for x in rand_scores) / max(len(rand_scores), 1)))
            score_rows.append((spec, at, per_k, time.time() - started))
    except BudgetExceeded as e:
        print(f"stopped: {e}")
        print(llm.report())
        return

    total_rel = sum(1 for (qid, _), rel in labeller.judgments.items() if rel and any(qid == p[1]["query_id"] for p in pilot))
    print(f"\nreference: {total_rel} relevant among the pilot candidates\n")
    print(f"{'screener':40s} {'recall':>7s} {'queries w/ a miss':>18s} {'keep rate':>10s} {'$ / 1k pairs':>13s}")
    for model, recall, missed, keep, per_k, _ in rows:
        print(f"{model:40s} {recall:7.1%} {missed:18d} {keep:10.1%} {per_k:13.4f}")

    # Union of two chat screeners: keep a record if either keeps it. Free, from the cached verdicts.
    if len(args.screen_models) > 1:
        print(f"\n{'union of two screeners':60s} {'recall':>7s} {'keep rate':>10s}")
        for n, a in enumerate(args.screen_models):
            for b in args.screen_models[n + 1:]:
                kept_rel = total_rel = kept_rand = n_rand = 0
                for name, q, criteria, top, rand in pilot:
                    va, vb = labeller.screen(q, criteria, top + rand, model=a), labeller.screen(q, criteria, top + rand, model=b)
                    kept = {i for i in top + rand if va.get(i, "maybe") != "no" or vb.get(i, "maybe") != "no"}
                    relevant = {i for i in top + rand if labeller.judgments.get((q["query_id"], i))}
                    kept_rel += len(relevant & kept)
                    total_rel += len(relevant)
                    kept_rand += len(kept & set(rand))
                    n_rand += len(rand)
                print(f"{a + ' + ' + b:60s} {kept_rel / max(total_rel, 1):7.1%} {kept_rand / max(n_rand, 1):10.1%}")

    if score_rows:
        print(f"\n{'scorer':40s} {'recall target':>13s} {'threshold':>10s} {'keep rate':>10s} {'$ / 1k pairs':>13s}")
        for spec, at, per_k, _ in score_rows:
            for target, threshold, keep in at:
                print(f"{spec:40s} {target:13.0%} {threshold:10.3f} {keep:10.1%} {per_k:13.4f}")
        for spec, at, per_k, _ in score_rows:
            # Treat the 98% row like a yes/no screener in the projection below.
            rows.append((spec + " @98%", 0.98, None, at[1][2], per_k, None))

    best = max((r for r in rows if r[2] is not None), key=lambda r: r[1])[0]
    if misses.get(best) and args.show_misses:
        print(f"\nrelevant records {best} dropped (up to {args.show_misses}):")
        for q, criteria, i in misses[best][:args.show_misses]:
            card = labeller.records[q["entity_type"]][i].card.replace("\n", " / ")
            print(f"- {q['query_id']} {q['query'][:80]!r}\n  criteria: {criteria}\n  record {i}: {card[:500]}")

    # ---- projection for the full run, per set ----
    # Judge and triage answers are cached, so a rerun may make no such calls; fall back to the first pilot's rates.
    judge_cost_each = llm.cost["adjudicate"] / llm.calls["adjudicate"] if llm.calls["adjudicate"] else 0.0008
    triage_cost_each = llm.cost["triage"] / llm.calls["triage"] if llm.calls["triage"] else 0.0185
    sets = []  # (name, queries, queries needing screening+judging, mean pool size, triage calls)
    synthetic_pools = [len(labeller.pool(q)) for q in synthetic]
    sets.append(("synthetic", len(synthetic), len(synthetic), sum(synthetic_pools) / max(len(synthetic_pools), 1), 0))
    for name in ("sample people", "sample companies"):
        qs = groups[name]
        curated = [q for q in qs if q.get("solvable") and q.get("criteria")]
        if curated:
            # Solvable set: every query is answerable and has criteria, so no triage and no narrowing.
            pools = [len(labeller.pool(q)) for q in curated]
            sets.append((name, len(qs), len(curated), sum(pools) / len(pools), len(qs) - len(curated)))
            continue
        # Original samples: estimate from those triaged here (share answerable, pool after narrowing).
        seen = [q for q in qs if q["query_id"] in labeller.criteria_cache]
        answerable = [q for q in seen if labeller.criteria_cache[q["query_id"]].get("answerable")]
        share = len(answerable) / max(len(seen), 1)
        pools = [len(labeller.pool(q)) for q in answerable] or [len(labeller.records[qs[0]["entity_type"]])]
        sets.append((name, len(qs), round(len(qs) * share), sum(pools) / len(pools), len(qs)))
    print(f"\nprojection per set (judge ${judge_cost_each * 1000:.2f} per 1k calls, triage ${triage_cost_each:.4f} per query; "
          f"samples estimated from the {triaged} triaged here):")
    print(f"  {'set':18s} {'queries':>8s} {'labelled':>9s} {'mean pool':>10s} {'pairs':>10s}")
    for name, n, labelled, pool, _ in sets:
        print(f"  {name:18s} {n:8d} {labelled:9d} {pool:10,.0f} {labelled * pool:10,.0f}")
    for model, recall, _, keep, per_k, _ in rows:
        print(f"\n  with {model} (recall {recall:.1%}, passes {keep:.1%} to the judge):")
        print(f"    {'set':18s} {'screen calls':>12s} {'screen $':>9s} {'judge calls':>12s} {'judge $':>8s} {'triage $':>9s} {'total $':>8s}")
        grand = 0.0
        for name, n, labelled, pool, triage_calls in sets:
            pairs = labelled * pool
            screen_calls = pairs / (1 if model.startswith(("jev:", "rerank:")) else args.screen_batch)
            screen_usd, judge_calls = pairs / 1000 * per_k, keep * pairs
            judge_usd, triage_usd = judge_calls * judge_cost_each, triage_calls * triage_cost_each
            total = screen_usd + judge_usd + triage_usd
            grand += total
            print(f"    {name:18s} {screen_calls:12,.0f} {screen_usd:9,.0f} {judge_calls:12,.0f} {judge_usd:8,.0f} "
                  f"{triage_usd:9,.0f} {total:8,.0f}")
        print(f"    {'all':18s} {'':12s} {'':9s} {'':12s} {'':8s} {'':9s} {grand:8,.0f}")
    print("\npilot spend:\n" + llm.report())


if __name__ == "__main__":
    main()
