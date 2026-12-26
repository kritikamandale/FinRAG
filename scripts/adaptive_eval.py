"""Reproduce the financial comparison without writing to any prior run."""

import argparse
import json
import os
import statistics
import time

from dotenv import load_dotenv

from finrag.provider import ProviderError, usage_log
from scripts.retrieval_audit import BASE, load, run_case, setup, trace


def timed(fn, live):
    calls = []
    token = usage_log.set(calls)
    t = time.perf_counter()
    try:
        for attempt in range(4):
            try:
                result = fn()
                return result, dict(elapsed_ms=(time.perf_counter() - t) * 1000, calls=calls)
            except ProviderError as error:
                if not live or attempt == 3 or error.code not in (0, 429, 500, 502, 503, 504):
                    raise
                time.sleep(15 if error.code == 429 else 3)
    finally:
        usage_log.reset(token)


def save(dest, rows):
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=2), encoding="utf8")
    tmp.replace(dest)


def main():
    load_dotenv(".env")
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    cases, docs, old = setup()
    dest = BASE / ("adaptive-live.json" if args.live else "adaptive-local.json")
    rows = load(dest) if args.resume and dest.exists() else []
    for c in cases:
        src = old[c["id"]]
        if args.live:
            assert os.environ["GEMINI_MODEL"] == src["model"]
        if any(t["id"] == c["id"] and t["source_fingerprint"] == src["fingerprint"] for t in rows):
            continue
        result, clock = timed(lambda: run_case(c, docs, args.live), args.live)
        item = trace(c, result)
        if not clock["calls"]:
            item["metrics"]["model"] = None
        item.update(
            clock, source_fingerprint=src["fingerprint"], model=src["model"] if args.live else "local"
        )
        rows = [r for r in rows if r["id"] != c["id"]] + [item]
        save(dest, rows)
        if clock["calls"]:
            time.sleep(2.5)
    print(
        len(rows),
        sum(x["metrics"]["correct"] for x in rows),
        statistics.median(x["elapsed_ms"] for x in rows),
    )


if __name__ == "__main__":
    main()
