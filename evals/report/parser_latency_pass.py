"""Second parse-latency pass: direct LLM calls (same prompt and settings as the service, no cache).
Each candidate runs its queries one at a time; candidates run in parallel. Also records cost per call."""
import asyncio, json, sys, time
from pathlib import Path
sys.path.insert(0, "evals/report")
from parser_compare import CANDIDATES, subset, slug, RUNS
from openai import AsyncOpenAI
from peoplesearch.config import Settings
from peoplesearch.app import make_stores
from peoplesearch.domain.people import build_domain
from peoplesearch.core.parsing import render_prompt

s = Settings()
neo4j, text = make_stores(s)
system = render_prompt(build_domain(neo4j, text, s.index_dir))
print("system prompt chars", len(system))
client = AsyncOpenAI(base_url=s.llm_base_url, api_key="injected-by-proxy", timeout=10, max_retries=0)
queries = subset(40)

async def one(name, spec):
    model, prov, effort = spec
    extra = {"usage": {"include": True}}
    if prov:
        extra["provider"] = {"order": [p for p in prov.split(",")], "allow_fallbacks": True}
    if effort:
        extra["reasoning"] = {"effort": effort}
    rows = []
    for q in [{"query": "software engineers at Stripe"}] + queries:
        t = time.perf_counter()
        try:
            r = await client.chat.completions.create(model=model, messages=[{"role": "system", "content": system},
                {"role": "user", "content": q["query"]}], response_format={"type": "json_object"}, temperature=0,
                max_tokens=1500, extra_body=extra)
            ms = (time.perf_counter() - t) * 1000
            u = r.usage.model_dump() if r.usage else {}
            ok = True
            try: json.loads(r.choices[0].message.content or "")
            except Exception: ok = False
            rows.append({"query_id": q.get("query_id"), "ms": round(ms, 1), "provider": getattr(r, "provider", None),
                         "cost": u.get("cost"), "prompt_tokens": u.get("prompt_tokens"),
                         "completion_tokens": u.get("completion_tokens"), "json_ok": ok})
        except Exception as e:
            rows.append({"query_id": q.get("query_id"), "ms": round((time.perf_counter() - t) * 1000, 1), "error": repr(e)[:200]})
    (RUNS / f"{slug(name)}.latency2.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows[1:]))
    ms = sorted(r["ms"] for r in rows[1:])
    cost = sum(r.get("cost") or 0 for r in rows[1:])
    print(f"{name:38s} p50 {ms[len(ms)//2]:.0f} p90 {ms[int(len(ms)*0.9)]:.0f}  cost ${cost:.4f}  errors {sum('error' in r for r in rows)}", flush=True)

async def main():
    await asyncio.gather(*(one(n, sp) for n, sp in CANDIDATES.items() if sp))
asyncio.run(main())
