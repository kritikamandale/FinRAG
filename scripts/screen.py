"""Stage annual PDFs separately. Require explicit review before catalog promotion."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "data/staging"
STAGE.mkdir(exist_ok=True, parents=True)
sources = json.loads(Path(__file__).with_name("candidates.json").read_text())


def fetch(k):
    _, url = sources[k]
    path = STAGE / (k + ".pdf")
    try:
        if any((f / path.name).exists() for f in (ROOT / "data", ROOT / "data/library", STAGE)):
            return "cached"
        with urlopen(url, timeout=60) as r:
            buf = r.read(80_000_001)
        if not buf.startswith(b"%PDF") or len(buf) > 80_000_000:
            return "not PDF or too large"
        partial = path.with_suffix(".part")
        partial.write_bytes(buf)
        partial.replace(path)
        return "staged"
    except OSError as exc:
        return str(exc)


def inspect(k):
    path = STAGE / (k + ".pdf")
    if not path.exists():
        return
    with pymupdf.open(path) as d:
        header = " ".join(" ".join(p.get_text().split()) for p in d[: min(20, len(d))])
        period = re.search(r"fiscal year ended.{0,55}", header, re.I)
        ident = sources[k][0].lower() in header.lower()
        print(k, len(d), ident, ascii(period[0] if period else header[:70]), flush=True)


if __name__ == "__main__":
    approved = json.loads(Path(__file__).with_name("approved.json").read_text())
    if any(sources[k] != v for k, v in approved.items()):
        raise ValueError("Review changed URL before downloading")
    with ThreadPoolExecutor(max_workers=3) as pool:
        for k, status in zip(approved, pool.map(fetch, approved)):
            print(k, status, flush=True)
    for k in approved:
        inspect(k)
