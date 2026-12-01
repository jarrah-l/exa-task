FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
# Data is mounted read-only; indexes (and the embedding cache) persist in ./var.
ENV PS_DATA_DIR=/app/data \
    PS_INDEX_DIR=/app/var/lancedb
EXPOSE 8000
CMD ["sh", "-c", "peoplesearch ingest --if-needed && peoplesearch serve --host 0.0.0.0 --port 8000"]
