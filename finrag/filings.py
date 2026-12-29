"""Official report PDFs for slim deployments that do not carry their own copies.

Only the pinned issuer links are ever requested, and a download is served only when its
SHA-256 matches the filing that every answer and page number was taken from.
"""

import hashlib
import logging
import os
import tempfile
from pathlib import Path
from threading import Lock
from time import monotonic

import httpx

from .paints import BASE, ROOT, URLS, read

MARKER = BASE / "source" / "on_demand"  # Written by scripts/bundle.py.
CACHE = Path(tempfile.gettempdir()) / "finrag-filings"
LIMIT = 150_000_000
SECONDS = 30
PIN = read(ROOT / "scripts/pinned.json")
lock = Lock()
log = logging.getLogger("uvicorn.error")


def on_demand():
    return MARKER.is_file()


def fetch(key):
    """Return a verified local copy, or None when the issuer's site cannot be reached."""
    if os.getenv("RENDER"):
        return None  # Its free plan includes 5 GB of traffic a month, about 100 large reports.
    target = CACHE / f"{key}.pdf"
    # One download at a time bounds disk use. A long queue falls back to the official link.
    if not lock.acquire(timeout=SECONDS):
        return None
    try:
        if target.is_file():
            target.touch()
            return target
        CACHE.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".part")
        checksum = hashlib.sha256()
        size = 0
        deadline = monotonic() + SECONDS
        try:
            with (
                httpx.stream(
                    "GET", URLS[key], follow_redirects=True, timeout=20, headers={"User-Agent": "Mozilla/5.0"}
                ) as response,
                temp.open("wb") as out,
            ):
                response.raise_for_status()
                for block in response.iter_bytes(1 << 16):
                    size += len(block)
                    if size > LIMIT:
                        raise ValueError(key)
                    if monotonic() > deadline:
                        raise httpx.ReadTimeout("Too slow")
                    checksum.update(block)
                    out.write(block)
            if checksum.hexdigest() != PIN[key]:
                raise ValueError(key)
            kept = sorted(CACHE.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
            for old in kept:
                size += old.stat().st_size
                if size > LIMIT:
                    old.unlink(missing_ok=True)
            temp.replace(target)
            return target
        except httpx.HTTPError as exc:
            log.warning("finrag filing_unreachable report=%s type=%s", key, type(exc).__name__)
            return None
        finally:
            temp.unlink(missing_ok=True)
    finally:
        lock.release()
