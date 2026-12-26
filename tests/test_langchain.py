import hashlib
import json

import numpy as np
import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableLambda

from finrag import api, provider
from finrag.extract import PageSplitter
from finrag.index import Report, build
from finrag.rag_chain import ask_reports
from finrag.retrievers import ReportRetriever


def test_splitter_preserves_page_and_dimensions():
    enc = api.encoder()
    assert isinstance(enc, Embeddings)
    page = Document(page_content="one two three four five six", metadata={"page": 11, "section": "notes"})
    split = PageSplitter(enc.tokenizer, 4, 2).split_documents([page])
    assert [d.page_content for d in split] == ["one two three four", "three four five six"]
    assert all(d.metadata == page.metadata for d in split)
    assert len(enc.embed_query("sales")) == 384
    assert np.allclose(enc.embed_documents(["sales"]), enc.encode(["sales"]))


def test_failed_embedding_preserves_snapshot(tmp_path, monkeypatch):
    path = tmp_path / "demo.npz"
    pdf = api.ROOT / "examples/northstar.pdf"
    enc = api.encoder()
    build(pdf, path, enc)
    before = hashlib.sha256(path.read_bytes()).digest()
    monkeypatch.setattr(enc, "embed_documents", lambda texts: [[0.0] * 128] * len(texts))
    with pytest.raises(ValueError, match="embedding matrix"):
        build(pdf, path, enc)
    assert hashlib.sha256(path.read_bytes()).digest() == before
    assert Report(path, enc).meta["source"] == pdf.name


def selected(key):
    title, path, idx = api.lookup(key)
    return key, title, path, api.report(idx)


library = pytest.mark.skipif(
    not (api.DATA / "metadata/apple-2025.json").exists(), reason="public library required"
)


@library
def test_document_and_scope():
    item = selected("apple-2025")
    hits = ReportRetriever(report=item[3]).invoke("What were total assets in FY2025?")
    row = next(d for d in hits if d.metadata["kind"] == "row" and "Total assets" in d.page_content)
    assert row.id.startswith("apple-2025:")
    assert row.metadata["page_number"] == 34 and row.metadata["values"]["2025"] == "359,241"
    for key in (
        "company",
        "fiscal_year",
        "report_type",
        "section_title",
        "source_url",
        "source_file",
        "cells",
        "parent",
    ):
        assert row.metadata[key]
    with pytest.raises(ValueError, match="mismatch"):
        ask_reports("Revenue?", [(item[0], "Tesla", item[2], item[3])])
    result = ask_reports("Compare Apple's revenue between 2024 and 2025.", [item])
    assert "25,126 USD millions" in result["answer"] and "6.43%" in result["answer"]
    assert result["answer"].count("[apple-2025 p. 32]") == 2


@library
def test_chain_regression_all_public_cases():
    for case in json.loads((api.ROOT / "evaluation/questions.json").read_text()):
        reports = [selected("berkshire" if k == "berkshire-2024" else k) for k in case["reports"]]
        result = ask_reports(case["question"], reports)
        expected = {(s["source_document"], s["page"]) for s in case["expected_sources"]}
        actual = {(s["document"], s["page"]) for s in result["sources"] if s["cited"]}
        assert actual == expected, case["id"]
        if not expected:
            assert result["answer"].startswith("Insufficient evidence")
        else:
            answer = result["answer"].replace(",", "")
            assert all(v + " " + case["unit"] in answer for v in case["expected_answer"]), case["id"]


def test_safe_rate_limit(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "example-only")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")

    def fail(*args, **kwargs):
        raise RuntimeError("429 secret payload")

    monkeypatch.setattr(provider, "client", lambda *_: RunnableLambda(fail))
    with pytest.raises(provider.ProviderError, match="rate limit") as error:
        provider.generate(provider.CELL_PROMPT, {}, ["F0"], "value")
    assert error.value.code == 429 and "secret" not in str(error.value)
