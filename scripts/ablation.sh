#!/bin/sh
# Backend ablation in one command, needing only Docker (the evals run inside the API image).
#
#   ./scripts/ablation.sh            start the stack if needed, run all 7 backend combinations
#   ./scripts/ablation.sh --judge    also LLM-judge the pooled sample-query results, then re-score
#
# Results: evals/runs/ablation.md and evals/runs/ablation.summary.json.
# Judging uses the OpenRouter key the stack already uses, and only labels results not judged before.
set -e
cd "$(dirname "$0")/.."

./run.sh
export OPENROUTER_KEY_FILE="${OPENROUTER_KEY_FILE:-/Users/work_trial/query_router/open_router_key}"
[ -f "$OPENROUTER_KEY_FILE" ] || export OPENROUTER_KEY_FILE=.secrets/no_key

SETS="sets/synthetic.jsonl sets/sample_people.jsonl sets/sample_companies.jsonl"
LABEL="embedder: ${PS_EMBED_MODEL:-openai/text-embedding-3-small}"

# A one-off container from the API image on the compose network: it reaches the API as http://api:8000.
evals() {
  docker compose run --rm --no-deps -T -v "$PWD/evals:/evals" -v "$PWD/data:/data:ro" -w /evals \
    api sh -c "$1"
}

evals "python ablation.py --sets $SETS --endpoint http://api:8000/search --k 10 20 --label '$LABEL'"

if [ "$1" = "--judge" ]; then
  # judge.py reads the raw corpus files, which ship inside the zip.
  evals "mkdir -p /tmp/corpus && python -m zipfile -e /data/5k_connected.zip /tmp/corpus && \
    python judge.py --sets sets/sample_people.jsonl sets/sample_companies.jsonl --runs runs/ablation-*.jsonl \
      --k 10 --people /tmp/corpus/people_sf_5k.jsonl --companies /tmp/corpus/companies_sf_5k.jsonl \
      --key-file /run/secrets/openrouter_key && \
    python ablation.py --sets $SETS --rescore --k 10 20 --label '$LABEL, judged'"
fi

echo
echo "Report: evals/runs/ablation.md"
