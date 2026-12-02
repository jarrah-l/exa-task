FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
# glibc gives each thread its own malloc arena; with LanceDB's worker threads that fragments into
# hundreds of MB of RSS that is never returned. Two arenas keep it bounded.
ENV MALLOC_ARENA_MAX=2 \
    # Data is mounted read-only; indexes and the embedding cache persist in ./var.
    PS_DATA_DIR=/app/data \
    PS_INDEX_DIR=/app/var/lancedb
EXPOSE 8000
CMD ["sh", "-c", "peoplesearch ingest --if-needed && peoplesearch serve --host 0.0.0.0 --port 8000"]
