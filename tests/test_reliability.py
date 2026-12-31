"""Damaged, replaced or malformed files must never produce an answer."""

import gzip
import json
import shutil

import numpy as np
import pymupdf
import pytest

from finrag import filings, paints, research
from finrag.research import ask

KEY = "sirca-2025"
FIGURE, EXCERPT = "Revenue", "What risks were disclosed about raw material prices?"


@pytest.fixture
def copy(monkeypatch, tmp_path):
    """One report's evidence in a private folder, laid out like a deployment without PDFs."""
    for folder, suffix in dict(chunks="json", facts="json", text="json", embeddings="npy").items():
        (tmp_path / folder).mkdir()
        shutil.copyfile(paints.BASE / folder / f"{KEY}.{suffix}", tmp_path / folder / f"{KEY}.{suffix}")
    (tmp_path / "catalog.json").write_text(json.dumps({KEY: paints.read(paints.BASE / "catalog.json")[KEY]}))
    monkeypatch.setattr(research, "BASE", tmp_path)
    monkeypatch.setattr(filings, "on_demand", lambda: True)
    for cached in (research.store, research.sparse, research._page_lookup, research._catalog_cached, research.facts):
        cached.cache_clear()
    yield tmp_path
    for cached in (research.store, research.sparse, research._page_lookup, research._catalog_cached, research.facts):
        cached.cache_clear()


def answered(question):
    return bool(ask(question, [KEY])["sources"])


def test_intact_copy_answers(copy):
    assert answered(FIGURE) and answered(EXCERPT)


@pytest.mark.parametrize("folder,question", [("facts", FIGURE), ("text", FIGURE), ("text", EXCERPT)])
def test_edited_evidence_is_not_used(copy, folder, question):
    path = copy / folder / f"{KEY}.json"
    body = path.read_bytes()
    path.write_bytes(body.replace(b"1", b"2", 1))
    assert not answered(question)
    path.write_bytes(body[: len(body) // 2])
    assert not answered(question)
    path.unlink()
    assert not answered(question)


def test_swapped_or_truncated_vectors_are_not_used(copy):
    path = copy / "embeddings" / f"{KEY}.npy"
    np.save(path, np.load(path)[::-1])
    assert not answered(EXCERPT)
    path.write_bytes(path.read_bytes()[:500])
    assert not answered(EXCERPT)
    assert answered(FIGURE)  # Figures do not depend on vectors.


def test_truncated_package_is_not_used(copy):
    path = copy / "facts" / f"{KEY}.json"
    packed = gzip.compress(path.read_bytes())
    path.unlink()
    (copy / "facts" / f"{KEY}.json.gz").write_bytes(packed)
    assert answered(FIGURE)
    (copy / "facts" / f"{KEY}.json.gz").write_bytes(packed[:-100])
    assert not answered(FIGURE)


def pdf(pages, **options):
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page().insert_text((72, 72), "Revenue 1")
    return document.tobytes(**options)


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not a pdf",
        b"%PDF-1.7\n" + b"\0" * 2000,
        pdf(60)[:3000],
        pdf(3),
        pdf(60, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y"),
    ],
    ids=["empty", "text", "broken", "truncated", "too short", "encrypted"],
)
def test_malformed_pdfs_never_enter_the_corpus(monkeypatch, tmp_path, body):
    (tmp_path / "source").mkdir()
    path = tmp_path / "source" / f"{KEY}.pdf"
    path.write_bytes(body)
    meta = dict(sha256=paints.digest(path), url=paints.URLS[KEY])
    path.with_suffix(".json").write_text(json.dumps(meta))
    monkeypatch.setattr(paints, "BASE", tmp_path)
    with pytest.raises(ValueError):  # Not the pinned filing.
        paints.AnnualReport(KEY)
    # Even a file that was pinned by mistake must be a complete, readable report.
    real = paints.read
    monkeypatch.setattr(paints, "read", lambda p: {KEY: meta["sha256"]} if p.name == "pinned.json" else real(p))
    with pytest.raises((ValueError, RuntimeError)):
        list(paints.AnnualReport(KEY).lazy_load())
