"""Measure end-to-end pipeline latency (in-process) over sample query files: p50/p95, cold vs warm."""
import asyncio, json, statistics, sys, time
from peoplesearch.app import build_pipeline
from peoplesearch.config import get_settings

async def main(paths):
    p = build_pipeline(get_settings())
    queries = []
    for path in paths:
        entity = "company" if "compan" in path else "person"
        queries += [(json.loads(l)["query"], entity) for l in open(path) if l.strip()]
    for label in ("cold", "warm"):
        times, routes = [], {}
        for q, t in queries:
            t0 = time.perf_counter()
            r = await p.search(q, 25, target=t)
            times.append((time.perf_counter() - t0) * 1000)
            routes[r.route] = routes.get(r.route, 0) + 1
        times.sort()
        print(f"{label}: n={len(times)} p50={statistics.median(times):.0f}ms p95={times[int(.95*len(times))]:.0f}ms max={times[-1]:.0f}ms routes={routes}")

asyncio.run(main(sys.argv[1:]))
