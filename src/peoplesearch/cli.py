"""Command line: ``peoplesearch ingest | vocab-local | serve | search``."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging

from peoplesearch.config import get_settings


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)  # schema "already exists" chatter
    ap = argparse.ArgumentParser(prog="peoplesearch")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ing = sub.add_parser("ingest", help="build the graph, text index and gazetteer from the data dir")
    ing.add_argument("--if-needed", action="store_true", help="skip if inputs are unchanged since the last build")
    sub.add_parser("vocab-local", help="embed the value vocabularies with the in-process model (PS_VALUE_EMBEDDER_DIR)")
    srv = sub.add_parser("serve", help="run the HTTP API")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8000)
    s = sub.add_parser("search", help="run one query and print the JSON response")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=10)
    s.add_argument("--type", choices=["person", "company"])
    s.add_argument("--backends", help="comma-separated subset of vector,lexical,graph (default: all)")
    args = ap.parse_args()
    settings = get_settings()

    if args.cmd == "ingest":
        from peoplesearch.app import make_stores
        from peoplesearch.domains import DEFAULT_DOMAIN, load_config
        from peoplesearch.ingest import input_fingerprint, is_current, run_ingest

        neo4j, text = make_stores(settings)
        neo4j.wait_until_ready()
        fp = input_fingerprint(settings.data_dir, f"openai:{settings.embed_model}", settings.domain_dir or DEFAULT_DOMAIN)
        if args.if_needed and is_current(settings.index_dir, fp, neo4j):
            logging.info("index is up to date; skipping ingest")
            return
        config = load_config(settings.domain_dir)
        print(json.dumps(run_ingest(config, settings.data_dir, settings.index_dir, neo4j, text, fp), indent=2))
        # Fresh vocabularies make any older local vectors stale: rebuild them, or drop them.
        print(json.dumps(build_local_vectors(settings), indent=2))
    elif args.cmd == "vocab-local":
        print(json.dumps(build_local_vectors(settings), indent=2))
    elif args.cmd == "serve":
        import uvicorn

        uvicorn.run("peoplesearch.api.app:app", host=args.host, port=args.port)
    elif args.cmd == "search":
        from peoplesearch.app import build_pipeline
        from peoplesearch.core.backends import Backends

        backends = Backends.parse(args.backends) if args.backends else None
        resp = asyncio.run(build_pipeline(settings).search(args.query, args.k, target=args.type, backends=backends))
        print(resp.model_dump_json(indent=2))


def build_local_vectors(settings) -> dict[str, int]:
    """Write ``<name>.local.npy`` for every vocabulary when a value embedder is configured, else remove them."""
    from peoplesearch.app import make_value_embedder
    from peoplesearch.core.vocab import VOCAB_DIR
    from peoplesearch.core.vocab_build import LOCAL_SUFFIX, write_local_vectors

    vocab_dir = settings.index_dir / VOCAB_DIR
    names = sorted(p.name.removesuffix(".values.json") for p in vocab_dir.glob("*.values.json"))
    embedder = make_value_embedder(settings)
    if embedder is None:
        for name in names:
            (vocab_dir / f"{name}{LOCAL_SUFFIX}.npy").unlink(missing_ok=True)
        return {}
    return {name: write_local_vectors(name, embedder, vocab_dir) for name in names}


if __name__ == "__main__":
    main()
