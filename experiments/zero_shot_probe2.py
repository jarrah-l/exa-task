"""Follow-up to zero_shot_probe.py: does resolving a *glossed* concept fix short words like "ai"?

The first probe showed that the bare string "ai" sits next to other short strings ("aca", "iam") in
embedding space, and that "ai companies" is pulled towards "<anything> companies". Here the concept is
phrased the way the parser would be asked to phrase it (a descriptive gloss without the generic head
noun), and the same nearest-neighbour test is repeated. It also times float32 vs float16 search and,
if the API is running locally, reads per-stage timings from /search.

Reuses the embedding cache in --out written by zero_shot_probe.py, so it costs well under a cent.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from zero_shot_probe import Embedder, as_list, load_corpus, nearest, pct  # noqa: E402

GLOSSES = {
    "ai": ["artificial intelligence", "artificial intelligence (AI) and machine learning",
           "company whose core product is built on AI / machine learning", "generative AI"],
    "devs": ["software development", "software engineering"],
    "crypto": ["cryptocurrency and blockchain"],
}
SEARCH_QUERIES = ["experienced devs from ai companies", "sales leaders at salesforce", "people that work at google",
                  "stanford grads who founded fintech startups", "companies similar to stripe",
                  "product designers who used to work at airbnb", "CTOs at healthcare companies",
                  "former google engineers now at startups"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/5k_connected.zip"))
    ap.add_argument("--key-file", type=Path, default=Path("/Users/work_trial/query_router/open_router_key"))
    ap.add_argument("--out", type=Path, default=Path("var/zs_probe"))
    ap.add_argument("--api", default="http://localhost:8000")
    args = ap.parse_args()
    key = args.key_file.read_text().strip()
    report: dict = {}

    employers, _, _, depts, _ = load_corpus(args.data)
    cat_count: dict[str, int] = {}
    for e in employers.values():
        for v in set(e["cats"] + as_list(e["industry"])):
            cat_count[v] = cat_count.get(v, 0) + 1
    cat_vocab = sorted(cat_count)
    dept_vocab = sorted(d for d in depts if d)
    emb = Embedder(key, args.out)
    cat16 = emb.embed_vocab("categories", cat_vocab)  # cache hit from the first probe
    dept_mat = emb.embed_vocab("departments", dept_vocab)

    for concept, glosses in GLOSSES.items():
        vecs = emb.embed(glosses)
        for g, v in zip(glosses, vecs):
            report[f"{concept} -> {g}"] = {"departments": nearest(dept_vocab, dept_mat, v, 4, depts)} if concept == "devs" else {}
            if concept == "devs":
                continue
            sims = (cat16 @ v.astype(np.float16)).astype(np.float32)
            top = nearest(cat_vocab, cat16, v, 30, cat_count)
            counts = {}
            for tau in (0.5, 0.55, 0.6, 0.65):
                vals = {cat_vocab[i] for i in np.nonzero(sims >= tau)[0]}
                counts[str(tau)] = {"values": len(vals),
                                    "employers": sum(1 for e in employers.values()
                                                     if vals & set(e["cats"] + as_list(e["industry"])))}
            report[f"{concept} -> {g}"] = {"top30": top, "by_threshold": counts}
            print(concept, "->", g, counts, flush=True)

    # Search speed: float16 matmul is slow on CPU; float32 should be several times faster.
    cat32 = cat16.astype(np.float32)
    q = emb.embed(["fintech"])[0]
    for label, mat, qq in [("fp16", cat16, q.astype(np.float16)), ("fp32", cat32, q)]:
        ts = []
        for _ in range(20):
            t = time.perf_counter()
            np.argpartition(-(mat @ qq), 50)[:50]
            ts.append((time.perf_counter() - t) * 1000)
        report[f"nn_ms_{label}"] = {k: round(v, 2) if isinstance(v, float) else v for k, v in pct(ts).items()}
    del cat32

    # Per-stage timings of the running service, if it is up. Read-only GETs.
    stages = []
    for q in SEARCH_QUERIES:
        try:
            url = f"{args.api}/search?" + urllib.parse.urlencode({"q": q, "k": 25})
            t = time.perf_counter()
            with urllib.request.urlopen(url, timeout=10) as r:
                body = json.load(r)
            stages.append({"q": q, "wall_ms": round((time.perf_counter() - t) * 1000), "route": body.get("route"),
                           "timings_ms": body.get("timings_ms"), "notes": body.get("notes", [])[:3]})
        except Exception as e:  # noqa: BLE001
            stages.append({"q": q, "error": repr(e)[:200]})
            break
    report["service_timings"] = stages
    (args.out / "report2.json").write_text(json.dumps(report, indent=1, default=str))
    print(json.dumps({k: v for k, v in report.items() if k.startswith("nn_") or k == "service_timings"}, indent=1))
    print(f"full report: {args.out / 'report2.json'}")


if __name__ == "__main__":
    main()
