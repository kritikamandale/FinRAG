"""Read-only page audit before indexing; keep layout text locally for review."""

import hashlib
import json
import re
from datetime import datetime, timezone

import pymupdf

from scripts.screen import ROOT, STAGE, sources

DATA = ROOT / "data"
CACHE = DATA / "pages"
CACHE.mkdir(exist_ok=True)
original = {r["id"]: r for r in json.loads((ROOT / "evaluation/library.json").read_text())}
original_titles = json.loads((ROOT / "scripts/reports.json").read_text())


def locate(key):
    if key == "berkshire-2024":
        return DATA / "berkshire-2024.pdf"
    p = DATA / "library" / (key + ".pdf")
    return p if p.exists() else STAGE / p.name


def inspect(key):
    path = locate(key)
    if not path.exists():
        return
    dest = CACHE / (key + ".json")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if dest.exists() and json.loads(dest.read_text(encoding="utf8"))["sha256"] == digest:
        return
    title, url = (
        ["Berkshire Hathaway", original[key]["source"]]
        if key == "berkshire-2024"
        else original_titles[key]
        if key in original
        else sources[key]
    )
    with pymupdf.open(path) as doc:
        pages = [p.get_text(sort=True) for p in doc]
        meta = doc.metadata
    head = " ".join(" ".join(pages[:25]).split())
    period = re.search(r"fiscal year ended\s+([A-Za-z]+ \d{1,2},?\s*20\d\d)", head, re.I)
    matches = [
        n
        for n, t in enumerate(pages, 1)
        if re.search(r"(?i)total\s+assets", t) and re.search("(?i)balance sheets?", t)
    ]
    out = dict(
        document_id=key,
        company=title,
        fiscal_year=int(key[-4:]),
        source_url=url,
        source_document=path.name,
        report_type="Annual / 10-K",
        sha256=digest,
        report_currency="USD",
        period_end=period[1] if period else None,
        publication_date=None,
        pdf_created=meta.get("creationDate"),
        publisher_title=meta.get("title"),
        inspected=datetime.now(timezone.utc).isoformat(),
        identity_match=title.lower() in head.lower(),
        balance_pages=matches,
        pages=pages,
    )
    temp = dest.with_suffix(".tmp")
    temp.write_text(json.dumps(out), encoding="utf8")
    temp.replace(dest)
    print(key, out["identity_match"], out["period_end"], matches[:3], flush=True)


if __name__ == "__main__":
    for k in list(sources) + list(original):
        inspect(k)
