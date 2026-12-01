"""Opt-in tracing of a search's intermediate steps, for debugging (``/search?debug=true``).

Stages call ``record(stage, **data)`` wherever something is worth seeing: both parsers' plans, the
routed execution plan, each retrieval step's own ranked list before fusion, and so on. Outside a
``tracing()`` block that call does nothing, so normal requests pay nothing and stage signatures
don't change. The active trace lives in a context variable, which asyncio tasks and the threadpool
the executor runs in both inherit.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterator


class Trace:
    def __init__(self) -> None:
        self.t0 = time.perf_counter()
        self.events: list[dict[str, Any]] = []


_current: ContextVar[Trace | None] = ContextVar("search_trace", default=None)


def active() -> bool:
    return _current.get() is not None


def current() -> Trace | None:
    return _current.get()


def record(stage: str, **data: Any) -> None:
    """Append an event (stamped with ms since the trace began) if a trace is being collected."""
    trace = _current.get()
    if trace is not None:
        at_ms = round((time.perf_counter() - trace.t0) * 1000, 1)
        trace.events.append({"stage": stage, "at_ms": at_ms, **data})


@contextmanager
def tracing() -> Iterator[Trace]:
    """Collect every ``record`` made inside the block."""
    trace = Trace()
    token = _current.set(trace)
    try:
        yield trace
    finally:
        _current.reset(token)
