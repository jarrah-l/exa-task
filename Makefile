OPENROUTER_KEY_FILE ?= /Users/work_trial/query_router/open_router_key
KEY_FILE := $(if $(wildcard $(OPENROUTER_KEY_FILE)),$(OPENROUTER_KEY_FILE),.secrets/no_key)
Q ?= people that work at google

.PHONY: up down logs install neo4j ingest dev search test

up: ## Start Neo4j + API in Docker (ingests on first run), then wait until the API answers
	@[ -n "$(wildcard data/*.zip data/*.jsonl)" ] || { echo "Put 5k_connected.zip (or the .jsonl files) in ./data first"; exit 1; }
	@mkdir -p .secrets var && touch .secrets/no_key
	@[ "$(KEY_FILE)" != ".secrets/no_key" ] || echo "No OpenRouter key at $(OPENROUTER_KEY_FILE): LLM parser disabled, rules only"
	OPENROUTER_KEY_FILE=$(KEY_FILE) docker compose up -d --build
	@echo "Waiting for the API (first run builds the indexes and downloads the embedding model)..."
	@until curl -sf localhost:8000/health >/dev/null; do sleep 3; done
	@echo "Ready: curl 'localhost:8000/search?q=people+that+work+at+google'"

down:
	OPENROUTER_KEY_FILE=$(KEY_FILE) docker compose down

logs:
	OPENROUTER_KEY_FILE=$(KEY_FILE) docker compose logs -f api

# ---- local development: Neo4j in Docker, the API in a local venv (fastest on a Mac) ----

install:
	python3 -m venv .venv && .venv/bin/pip install -q -e ".[fastembed,wordllama,dev]"

neo4j:
	@mkdir -p .secrets && touch .secrets/no_key
	OPENROUTER_KEY_FILE=$(KEY_FILE) docker compose up -d --wait neo4j

ingest: neo4j
	.venv/bin/peoplesearch ingest

dev: neo4j
	.venv/bin/peoplesearch ingest --if-needed
	PS_LLM_API_KEY_FILE=$(OPENROUTER_KEY_FILE) .venv/bin/peoplesearch serve

search: ## make search Q="sales leaders at salesforce"
	@curl -sG localhost:8000/search --data-urlencode "q=$(Q)" -d k=5 | python3 -m json.tool

test:
	.venv/bin/python -m pytest -q
