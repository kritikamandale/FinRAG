"""Offline checks for the indexed public reports. Values in USD millions."""
import hashlib
import json
import pymupdf
from finrag.index import ROOT, Encoder, Report
from finrag.answers import local
from scripts.library import SOURCES, LIB

# PDF page (one-based), label and year-specific value read from that filing.
CHECKS = {
    "alphabet-2024": (57, "Total assets", "450,256"),
    "amazon-2024": (51, "Total assets", "624,894"),
    "amazon-2025": (50, "Total assets", "818,042"),
    "apple-2024": (34, "Total assets", "364,980"),
    "apple-2025": (34, "Total assets", "359,241"),
    "berkshire-2023": (95, "Total liabilities", "499,208"),
    "berkshire-2024": (88, "Total assets", "1,153,881"),
    "berkshire-2025": (92, "Total assets", "1,222,176"),
    "meta-2024": (88, "Total assets", "276,054"),
    "nvidia-2024": (152, "Total assets", "65,728"),
    "nvidia-2025": (146, "Total assets", "111,601"),
}


def verify():
    encoder = Encoder()
    hashes = set()
    result = []
    for key, (page, metric, value) in CHECKS.items():
        original = key == "berkshire-2024"
        path = (ROOT / "data" if original else LIB) / (key + ".pdf")
        index = path.with_name("berkshire.npz") if original else path.with_suffix(".npz")
        if not index.exists():
            print(key, "not indexed")
            continue
        item = Report(index, encoder)
        meta = item.meta
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest not in hashes and digest == meta["sha256"], key
        hashes.add(digest)
        year = key[-4:]
        question = f"What were {metric.lower()} in {year}?"
        with pymupdf.open(path) as doc:
            pages = len(doc)
            raw = doc[page-1].get_text(sort=True)
            assert value in raw and metric.lower() in raw.lower() and year in raw, key
        hits = item.search(question)
        answer = local(question, hits)
        ok = value in answer and f"p. {page}]" in answer and any(
            h["page"] == page and h.get("values",{}).get(year) == value
            and h["label"].lower() == metric.lower() for h in hits)
        print(key, "ok" if ok else "CHECK", ascii(answer[:210]))
        if ok:
            result.append(dict(id=key, pages=pages, records=len(meta["rows"]),
                tables=len(meta["parents"]), table_rows=sum(r["kind"]=="row" for r in meta["rows"]),
                pdf_page=page, metric=metric, usd_millions=value, sha256=digest,
                source="https://www.berkshirehathaway.com/2024ar/2024ar.pdf" if original else SOURCES[key][1]))
    if len(result) != len(CHECKS):
        raise SystemExit("Coverage incomplete")
    print({k:sum(r[k] for r in result) for k in ("pages","records","table_rows","tables")})
    (ROOT / "evaluation/library.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    verify()
