#!/bin/sh
# Quality evals in a Claude Code cloud session (latency numbers stay on the Mac).
#
#   ./scripts/cloud_evals.sh                   bring up Neo4j + API (ingesting on first run), then exit
#   ./scripts/cloud_evals.sh evals/ablation.py --sets ... --split heldout --concurrency 8
#                                              ...then run that eval command from evals/
#
# The cloud environment injects the OpenRouter key as a network secret for *.openrouter.ai. That
# wildcard does not cover the bare openrouter.ai host, so everything here calls www.openrouter.ai, and
# the key value the code sees is a placeholder the proxy replaces.
#
# Deadlines are raised so parsing and reranking always finish: cloud round trips to OpenRouter are
# slower than from the Mac, and quality runs should not depend on them. Latency from these runs is
# not comparable with the Mac's.
set -e
cd "$(dirname "$0")/.."

export PS_LLM_BASE_URL=https://www.openrouter.ai/api/v1
export PS_LLM_API_KEY=injected-by-proxy
export PS_LLM_DEADLINE_MS="${PS_LLM_DEADLINE_MS:-8000}"
export PS_TOTAL_DEADLINE_MS="${PS_TOTAL_DEADLINE_MS:-20000}"
export OPENROUTER_BASE_URL=https://www.openrouter.ai/api/v1  # evals/judge.py and evals/llm.py
export OPENROUTER_API_KEY=injected-by-proxy

if ! docker info >/dev/null 2>&1; then
  (dockerd >/tmp/dockerd.log 2>&1 &)
  until docker info >/dev/null 2>&1; do sleep 1; done
fi

[ -f data/5k_connected.zip ] || cp /mnt/project-files/5k_connected.zip data/
mkdir -p .secrets var && touch .secrets/no_key
OPENROUTER_KEY_FILE=.secrets/no_key docker compose up -d --wait neo4j

[ -x .venv/bin/peoplesearch ] || { python3 -m venv .venv && .venv/bin/pip install -q -e ".[dev]"; }
.venv/bin/peoplesearch ingest --if-needed  # first run embeds ~7M tokens: about $0.15 and 3-4 minutes

if ! curl -sf localhost:8000/health >/dev/null; then
  nohup .venv/bin/peoplesearch serve >var/serve.log 2>&1 &
  until curl -sf localhost:8000/health >/dev/null; do sleep 2; done
fi
echo "API ready on :8000 (log: var/serve.log)"

if [ $# -gt 0 ]; then
  script="$1"; shift
  cd evals && ../.venv/bin/python "../$script" "$@"
fi
