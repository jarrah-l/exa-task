"""Where does the graph step's time go? Replays recorded plans against a live Neo4j and splits each
graph call into: planning (EXPLAIN), server execution, row transfer, and Python row handling.

Usage: python scripts/profile_graph.py evals/multihop/runs/nested6-cloud.jsonl [--limit 40]
Read-only: it only runs the compiled read queries (and EXPLAIN of them).
"""

from __future__ import annotations

import argparse
import json
import statistics
import time

from peoplesearch.config import get_settings
from peoplesearch.core.plan import QueryPlan
from peoplesearch.domain.people.graph import PeopleGraph, compile_company_query, compile_person_query
from peoplesearch.infra.neo4j_client import Neo4jClient


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 1) if xs else 0.0


def graph_constraints(plan: QueryPlan):
    """The constraints the executor sends to the graph (its own nested plans stay inside)."""
    from peoplesearch.domain.people.catalog import CATALOG

    return [c for c in plan.constraints if (s := CATALOG.get(c.field)) is not None and s.backend.value == "graph"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--candidates", type=int, default=2000)
    ap.add_argument("--split", help="profile only this split (e.g. heldout)")
    ap.add_argument("--warm-split", help="first run this split's plans once, as the startup warmup would")
    ap.add_argument("--first-only", action="store_true",
                    help="time only each query's first run, as a user sees it (no EXPLAIN before it)")
    args = ap.parse_args()
    s = get_settings()
    db = Neo4jClient(s.neo4j_uri, s.neo4j_user, s.neo4j_password)
    graph = PeopleGraph(db)
    session = db.driver.session()

    def timed(cypher: str, params: dict) -> dict:
        t = time.perf_counter()
        result = session.run(cypher, params)
        records = list(result)
        wall = (time.perf_counter() - t) * 1000
        summ = result.consume()
        return {"wall": wall, "avail": summ.result_available_after or 0,
                "consumed": summ.result_consumed_after or 0, "rows": len(records)}

    rtt = []
    for _ in range(20):
        t = time.perf_counter()
        session.run("RETURN 1").consume()
        rtt.append((time.perf_counter() - t) * 1000)
    print(f"round trip RETURN 1: p50 {pct(rtt, .5)} ms")

    rows = [json.loads(line) for line in open(args.runs)]
    rows = [r for r in rows if r.get("plan") and r.get("route") != "text"]
    if args.warm_split:
        t = time.perf_counter()
        for r in rows:
            if r.get("split") == args.warm_split:
                plan = QueryPlan.model_validate(r["plan"])
                if cons := graph_constraints(plan):
                    graph.find(plan.target, cons, args.candidates)
        print(f"warmed on {args.warm_split} in {(time.perf_counter() - t) * 1000:.0f} ms")
    if args.split:
        rows = [r for r in rows if r.get("split") == args.split]
    if args.limit:
        rows = rows[: args.limit]
    if args.first_only:
        firsts = []
        for r in rows:
            plan = QueryPlan.model_validate(r["plan"])
            if cons := graph_constraints(plan):
                t = time.perf_counter()
                graph.find(plan.target, cons, args.candidates)
                firsts.append(((time.perf_counter() - t) * 1000, r["query"]))
        xs = [f for f, _ in firsts]
        print(f"first find     n {len(xs)} p50 {pct(xs, .5)} p90 {pct(xs, .9)} max {pct(xs, 1)}")
        for f, q in sorted(firsts, reverse=True)[:5]:
            print(f"  {f:.0f} ms  {q}")
        return
    out = []
    for r in rows:
        plan = QueryPlan.model_validate(r["plan"])
        cons = graph_constraints(plan)
        if not cons:
            continue
        t = time.perf_counter()
        if plan.target == "company":
            cypher, params = compile_company_query(cons, args.candidates)
        else:
            cypher, params, _ = compile_person_query(cons, args.candidates)
        compile_ms = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        session.run("EXPLAIN " + cypher, params).consume()
        plan_ms = (time.perf_counter() - t) * 1000  # first sight of this statement text: planning only
        cold_t = time.perf_counter()
        graph.find(plan.target, cons, args.candidates)
        find_after_plan = (time.perf_counter() - cold_t) * 1000
        warm = timed(cypher, params)
        t = time.perf_counter()
        graph.find(plan.target, cons, args.candidates)
        find_warm = (time.perf_counter() - t) * 1000
        out.append({"id": r["query_id"], "q": r["query"], "compile": compile_ms, "plan": plan_ms,
                    "find_planned": find_after_plan, "exec_avail": warm["avail"], "exec_consumed": warm["consumed"],
                    "wall_warm": warm["wall"], "rows": warm["rows"], "find_warm": find_warm,
                    "eval_graph_ms": r.get("timings", {}).get("graph")})
    for k in ("compile", "plan", "find_planned", "exec_avail", "exec_consumed", "wall_warm", "find_warm", "rows"):
        xs = [o[k] for o in out]
        print(f"{k:14s} p50 {pct(xs, .5):8} p90 {pct(xs, .9):8} max {pct(xs, 1):8}")
    print("\nslowest planning:")
    for o in sorted(out, key=lambda o: -o["plan"])[:5]:
        print(f"  plan {o['plan']:.0f} warm {o['find_warm']:.0f} rows {o['rows']}  {o['q']}")
    print("\nslowest warm find:")
    for o in sorted(out, key=lambda o: -o["find_warm"])[:5]:
        print(f"  warm {o['find_warm']:.0f} server {o['exec_consumed']+o['exec_avail']:.0f} rows {o['rows']}  {o['q']}")
    json.dump(out, open("profile_graph.out.json", "w"), indent=1)
    session.close()


if __name__ == "__main__":
    main()
