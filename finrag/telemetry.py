"""Request-local diagnostics. No text, credentials, account identifiers or vectors."""

import json
import logging
import os
import time
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from secrets import token_hex

from scripts.download_reranker import REV

from . import provider

active = ContextVar("finrag_trace", default=None)
logger = logging.getLogger("uvicorn.error")


def stage(fn):
    @wraps(fn)
    def timed(state):
        trace = active.get()
        if trace is None:
            return fn(state)
        start = time.perf_counter()
        try:
            result = fn(state)
            if fn.__name__ == "retrieve":
                trace["retrieval"].append(
                    dict(
                        route=state["kind"],
                        reports=len(state["keys"]),
                        matches=sum(len(v) for v in result["docs"].values()),
                    )
                )
            return result
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            trace["stages_ms"][fn.__name__] = round(
                trace["stages_ms"].get(fn.__name__, 0) + elapsed, 2
            )

    return timed


@contextmanager
def measure(cloud):
    start = time.perf_counter()
    rank = os.getenv("FINRAG_RANKING", "baseline")
    usage = provider.usage_log.get()
    if usage is None:
        usage = []
    offset = len(usage)
    token = provider.usage_log.set(usage)
    trace = dict(
        id=token_hex(8),
        stages_ms={},
        retrieval=[],
        outcome="error",
        embedding="bge-small-en-v1.5@ea104dacec62",
        ranking=rank if rank in ("baseline", "fusion", "neural") else "unknown",
        reranker=REV[:12] if rank == "neural" else None,
        cloud_requested=cloud,
    )
    handle = active.set(trace)
    try:
        yield trace
    finally:
        active.reset(handle)
        provider.usage_log.reset(token)
        calls = usage[offset:]
        trace.update(
            ms=round((time.perf_counter() - start) * 1000, 2),
            calls=len(calls),
            tokens=sum(
                (c.get("tokens") or {}).get("total_tokens", 0) or 0 for c in calls
            ),
            token_counts_complete=all(bool(c.get("tokens")) for c in calls),
        )
        if calls:
            trace["model"] = os.getenv("GEMINI_MODEL", "")[:64]
        logger.info("finrag_trace %s", json.dumps(trace, separators=(",", ":")))
