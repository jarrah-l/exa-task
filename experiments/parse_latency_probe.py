"""Where does LLM parse latency go? Network setup, OpenRouter overhead, provider time to first token,
reasoning/output tokens and prompt size, per provider setting. Run inside the API image with the
server's env (it builds the real pipeline to get the real prompt and client).

    python experiments/parse_latency_probe.py [--n 20]
"""

import argparse
import asyncio
import statistics
import time

import httpx

from peoplesearch.app import build_pipeline
from peoplesearch.config import get_settings

QUERIES = [
    "fun ai companies that hire from international universities", "experienced devs in ai companies",
    "former OpenAI directors", "sales leaders at fintech startups", "product managers who went to Stanford",
    "series B healthcare companies in New York", "ex-Google engineers who founded startups",
    "designers at consumer apps with 50-200 employees", "VPs of marketing at B2B SaaS companies",
    "data scientists who studied at MIT and work in climate tech", "recruiters at robotics companies",
    "security engineers at crypto exchanges", "founders who previously worked at Stripe",
    "biotech companies founded after 2018", "people who worked at both Meta and Apple",
    "machine learning researchers at small AI labs", "CFOs of public companies in the bay area",
    "early employees at Airbnb", "devrel people at developer tools companies", "logistics startups hiring ops managers",
]


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(q * (len(xs) - 1)))] if xs else float("nan")


def summary(name, rows):
    def col(k):
        return [r[k] for r in rows if r.get(k) is not None]
    print(f"\n== {name} ({len(rows)} calls)")
    for k in ("ttfb_ms", "first_token_ms", "total_ms", "prompt_tokens", "completion_tokens", "reasoning_tokens"):
        v = col(k)
        if v:
            print(f"  {k:18s} p50 {pct(v, .5):7.0f}  p90 {pct(v, .9):7.0f}  max {max(v):7.0f}")
    print("  providers:", {p: sum(1 for r in rows if r.get("provider") == p) for p in {r.get('provider') for r in rows}})
    print("  over 650 ms:", sum(1 for r in rows if r["total_ms"] > 650), "| errors:", sum(1 for r in rows if r.get("error")))


async def network(base_url: str, key: str):
    url = base_url.rstrip("/") + "/models"
    print("== network to", url)
    for reuse in (False, True):
        times = []
        async with httpx.AsyncClient(http2=False) as client:
            for i in range(6):
                c = client if reuse else httpx.AsyncClient()
                t0 = time.perf_counter()
                r = await c.get(url, headers={"Authorization": f"Bearer {key}"})
                times.append((time.perf_counter() - t0) * 1000)
                if not reuse:
                    await c.aclose()
        print(f"  {'reused connection' if reuse else 'new connection   '}: " + ", ".join(f"{t:.0f}" for t in times[1:]) + " ms"
              f"  (status {r.status_code})")


async def call(llm, query, extra, max_tokens):
    t0 = time.perf_counter()
    row = {}
    try:
        stream = await llm.client.chat.completions.create(
            model=llm.model,
            messages=[{"role": "system", "content": llm.system_prompt}, {"role": "user", "content": query}],
            response_format={"type": "json_object"}, temperature=0, max_tokens=max_tokens, stream=True,
            stream_options={"include_usage": True}, extra_body=extra)
        async for chunk in stream:
            now = (time.perf_counter() - t0) * 1000
            row.setdefault("ttfb_ms", now)
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                row.setdefault("first_token_ms", now)
            row["provider"] = getattr(chunk, "provider", None) or row.get("provider")
            if chunk.usage:
                u = chunk.usage
                row["prompt_tokens"] = u.prompt_tokens
                row["completion_tokens"] = u.completion_tokens
                det = getattr(u, "completion_tokens_details", None)
                row["reasoning_tokens"] = getattr(det, "reasoning_tokens", None) if det else None
    except Exception as e:  # noqa: BLE001
        row["error"] = repr(e)[:200]
    row["total_ms"] = (time.perf_counter() - t0) * 1000
    return row


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    args = ap.parse_args()
    settings = get_settings()
    llm = build_pipeline(settings).parser.slow
    print("model:", llm.model, "| system prompt chars:", len(llm.system_prompt), "| deadline:", settings.llm_deadline_ms)
    await network(settings.llm_base_url, settings.resolved_llm_key())
    base = dict(llm.extra_body)
    arms = {
        "current (as served)": (base, 1500),
        "Cerebras only, no fallbacks": ({**base, "provider": {"order": ["Cerebras"], "allow_fallbacks": False}}, 1500),
        "Groq only, no fallbacks": ({**base, "provider": {"order": ["Groq"], "allow_fallbacks": False}}, 1500),
    }
    queries = QUERIES[: args.n]
    await call(llm, "warm up", base, 50)  # open the keep-alive connection, as a running server has it
    for name, (extra, max_tokens) in arms.items():
        rows = []
        for i, q in enumerate(queries):
            rows.append(await call(llm, f"{q} (#{i})", extra, max_tokens))  # suffix: no cached replies
        summary(name, rows)


if __name__ == "__main__":
    asyncio.run(main())
