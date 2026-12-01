FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
# wordllama (offline test embedder) is left out: it has no arm64 Linux wheel and would need a compiler.
RUN pip install --no-cache-dir ".[fastembed]"
# Data is mounted read-only; indexes and the downloaded embedding model persist in ./var.
ENV PS_DATA_DIR=/app/data \
    PS_INDEX_DIR=/app/var/lancedb \
    FASTEMBED_CACHE_PATH=/app/var/models
EXPOSE 8000
CMD ["sh", "-c", "peoplesearch ingest --if-needed && peoplesearch serve --host 0.0.0.0 --port 8000"]
