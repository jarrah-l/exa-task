"""Thin Neo4j wrapper: connection handling, batched writes, and reads returning plain dicts."""

from __future__ import annotations

import time
from typing import Any, Iterable

from neo4j import GraphDatabase, Query


class Neo4jClient:
    def __init__(self, uri: str, user: str, password: str, read_timeout_s: float = 5.0):
        # Fail fast when the database is down or stuck: the driver's defaults retry a lost connection
        # for up to 30 s with backoff, which turned one search during a database restart into 57 s.
        self.driver = GraphDatabase.driver(uri, auth=(user, password), connection_timeout=2.0,
                                           connection_acquisition_timeout=2.0, max_transaction_retry_time=1.0)
        self.read_timeout_s = read_timeout_s

    def wait_until_ready(self, timeout_s: float = 90) -> None:
        deadline = time.monotonic() + timeout_s
        while True:
            try:
                self.driver.verify_connectivity()
                return
            except Exception:
                if time.monotonic() > deadline:
                    raise
                time.sleep(1.5)

    def read(self, cypher: str, **params: Any) -> list[dict[str, Any]]:
        records, _, _ = self.driver.execute_query(Query(cypher, timeout=self.read_timeout_s), params, routing_="r")
        return [r.data() for r in records]

    def write(self, cypher: str, **params: Any) -> None:
        self.driver.execute_query(cypher, params)

    def run_autocommit(self, cypher: str, **params: Any) -> None:
        """For statements that manage their own transactions (``CALL { } IN TRANSACTIONS``)."""
        with self.driver.session() as session:
            session.run(cypher, params).consume()

    def write_batches(self, cypher: str, rows: Iterable[dict[str, Any]], batch: int = 2000) -> int:
        """Run ``cypher`` (which should ``UNWIND $rows AS row``) over rows in batches."""
        buf, n = [], 0
        for row in rows:
            buf.append(row)
            if len(buf) >= batch:
                self.write(cypher, rows=buf)
                n += len(buf)
                buf = []
        if buf:
            self.write(cypher, rows=buf)
            n += len(buf)
        return n

    def close(self) -> None:
        self.driver.close()
