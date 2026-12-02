#!/bin/sh
# One-command start without make or git: Neo4j + API in Docker. Needs only Docker Desktop.
# Usage: ./run.sh            (start, ingesting on first run)
#        ./run.sh down       (stop)
set -e
cd "$(dirname "$0")"

KEY_FILE="${OPENROUTER_KEY_FILE:-/Users/work_trial/query_router/open_router_key}"
if [ ! -f "$KEY_FILE" ]; then
  mkdir -p .secrets && : > .secrets/no_key
  KEY_FILE=.secrets/no_key
  echo "No OpenRouter key found: LLM parser disabled, every query is searched as plain text"
fi
export OPENROUTER_KEY_FILE="$KEY_FILE"

if [ "$1" = "down" ]; then
  docker compose down
  exit 0
fi

found=""
for f in data/*.zip data/*.jsonl; do [ -e "$f" ] && found=1; done
[ -n "$found" ] || { echo "Put 5k_connected.zip in ./data first"; exit 1; }
mkdir -p var
docker compose up -d --build
echo "Waiting for the API (first run embeds the corpus and builds the indexes)..."
# Show the latest progress line from the API container while waiting.
last=""
until curl -sf localhost:8000/health >/dev/null; do
  line=$(docker compose logs --no-log-prefix --tail 1 api 2>/dev/null | tail -n 1)
  if [ -n "$line" ] && [ "$line" != "$last" ]; then echo "  $line"; last="$line"; fi
  sleep 3
done
echo "Ready: curl 'localhost:8000/search?q=people+that+work+at+google'"
