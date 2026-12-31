"""Approved issuer registry and PDF layout reader."""

import gzip
import hashlib
import json
import zlib
from pathlib import Path

from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/paints"
URLS = json.loads((ROOT / "scripts/paints.json").read_text())
NAMES = dict(
    asian="Asian Paints Limited",
    berger="Berger Paints India Limited",
    nerolac="Kansai Nerolac Paints Limited",
    indigo="Indigo Paints Limited",
    akzo="Akzo Nobel India Limited",
    shalimar="Shalimar Paints Limited",
    sirca="Sirca Paints India Limited",
)


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)


def locate(path):
    """Deployment bundles store text artifacts as name.json.gz beside the logical name."""
    packed = path.with_name(path.name + ".gz")
    return packed if not path.exists() and packed.exists() else path


def stamp(path):
    return locate(path).stat().st_mtime_ns


def read(path):
    actual = locate(path)
    data = actual.read_bytes()
    try:
        return json.loads(data if actual == path else gzip.decompress(data))
    except (EOFError, zlib.error):
        raise ValueError(f"Damaged file {actual.name}") from None


def digest(path):
    """SHA-256 of the logical content, read in blocks so large PDFs never fill memory."""
    actual = locate(path)
    with actual.open("rb") if actual == path else gzip.open(actual) as f:
        try:
            return hashlib.file_digest(f, "sha256").hexdigest()
        except (EOFError, zlib.error):
            raise ValueError(f"Damaged file {actual.name}") from None


def lines(words):
    rows = []
    for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
        y = (w[1] + w[3]) / 2
        if not rows or y - rows[-1][0] > 3.8:
            rows.append((y, []))
        rows[-1][1].append(w)
    return "\n".join(" ".join(w[4] for w in sorted(row)).strip() for _, row in rows)


class AnnualReport(BaseLoader):
    def __init__(self, key):
        self.key = key
        self.path = BASE / "source" / f"{key}.pdf"
        self.meta = read(self.path.with_suffix(".json"))
        if (
            self.meta["sha256"] != read(ROOT / "scripts/pinned.json")[key]
            or self.meta["url"] != URLS[key]
            or digest(self.path) != self.meta["sha256"]
        ):
            raise ValueError(key)

    def lazy_load(self):
        import pymupdf  # Build-time only. The deployed app never parses PDFs.

        with pymupdf.open(self.path) as pdf:
            if not pdf.is_pdf or pdf.needs_pass or len(pdf) < 50:
                raise ValueError(self.key)
            from .sectors import anchors

            pos = 0
            for p in pdf:
                halves = [[], []] if p.rect.width > 1.25 * p.rect.height else [[]]
                for w in p.get_text("words"):
                    halves[
                        int(len(halves) == 2 and (w[0] + w[2]) > p.rect.width)
                    ].append(w)
                for side, words in enumerate(halves):
                    content = lines(words)
                    if pos < anchors(self.key)[0] - 2:
                        blocks = p.get_text("blocks")
                        content = (
                            "\n".join(
                                " ".join(b[4].split())
                                for b in blocks
                                if len(halves) == 1
                                or int(b[0] + b[2] > p.rect.width) == side
                            )
                            or content
                        )
                    pos += 1
                    yield Document(
                        page_content=content,
                        metadata=dict(report=self.key, page=p.number + 1, side=side),
                    )


def extract(key):
    loader = AnnualReport(key)
    path = BASE / "text" / f"{key}.json"
    if (
        path.exists()
        and read(path).get("layout") == 2
        and read(path)["sha256"] == loader.meta["sha256"]
    ):
        return
    docs = [dict(**d.metadata, text=d.page_content) for d in loader.lazy_load()]
    save(path, dict(**loader.meta, layout=2, pages=docs))
    print(key, len(docs), sum(len(d["text"]) for d in docs), flush=True)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(4) as pool:
        list(pool.map(extract, sorted(URLS)))
