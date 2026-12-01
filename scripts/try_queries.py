"""Run a handful of queries through the pipeline in-process and print a compact summary."""
import asyncio, sys, time
from peoplesearch.app import build_pipeline
from peoplesearch.config import get_settings

QUERIES = sys.argv[1:] or [
    "people that work at google",
    "senior backend engineers in Berlin",
    "Spotify engineers that work on search",
    "head of AI at companies similar to pitchbook",
    "people who worked at openai and have since left",
    "Microsoft employees that attended Berkeley or Michigan",
    "sales leaders at salesforce",
    "founders based in the Bay Area with company size 150 - 600 employees",
    "people posting about AI security, SAST, DAST",
    "engineers in sf with a masters degree from Stanford",
    "email marketing companies similar to reply.io",
    "companies building developer tools for CI/CD",
]

async def main():
    p = build_pipeline(get_settings())
    await p.search("warmup", 5)
    for q in QUERIES:
        t = time.perf_counter()
        r = await p.search(q, 5)
        ms = (time.perf_counter() - t) * 1000
        print(f"\n### {q}  [{r.route}] {ms:.0f}ms {r.timings_ms}")
        print("   plan:", [c.describe() for c in r.plan.constraints], "| text:", r.plan.text_query)
        for n in r.notes: print("   note:", n)
        for x in r.results:
            d = x.display
            ev = " | ".join(e.text[:90] for e in x.evidence[:2])
            print(f"   - [{x.type}{' partial' if x.partial else ''}] {d.get('name')} — {d.get('title') or d.get('industry')} @ {d.get('company') or ''} :: {ev}")

asyncio.run(main())
