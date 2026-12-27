import hashlib

import numpy as np
import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableLambda

from finrag import provider
from finrag.extract import PageSplitter
from finrag.index import Report, build
from finrag.research import encoder


def test_splitter_preserves_page_and_dimensions():
    enc = encoder()
    assert isinstance(enc, Embeddings)
    page = Document(
        page_content="one two three four five six",
        metadata={"page": 11, "section": "notes"},
    )
    split = PageSplitter(enc.tokenizer, 4, 2).split_documents([page])
    assert [d.page_content for d in split] == [
        "one two three four",
        "three four five six",
    ]
    assert all(d.metadata == page.metadata for d in split)
    assert len(enc.embed_query("sales")) == 384
    assert np.allclose(enc.embed_documents(["sales"]), enc.encode(["sales"]))


def test_failed_embedding_preserves_snapshot(tmp_path, monkeypatch):
    path = tmp_path / "demo.npz"
    from scripts.make_sample import create

    pdf = tmp_path / "fixture.pdf"
    create(pdf)
    enc = encoder()
    build(pdf, path, enc)
    before = hashlib.sha256(path.read_bytes()).digest()
    monkeypatch.setattr(
        enc, "embed_documents", lambda texts: [[0.0] * 128] * len(texts)
    )
    with pytest.raises(ValueError, match="embedding matrix"):
        build(pdf, path, enc)
    assert hashlib.sha256(path.read_bytes()).digest() == before
    assert Report(path, enc).meta["source"] == pdf.name


def test_safe_rate_limit(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "example-only")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")

    def fail(*args, **kwargs):
        raise RuntimeError("429 secret payload")

    monkeypatch.setattr(provider, "client", lambda *_: RunnableLambda(fail))
    with pytest.raises(provider.ProviderError, match="rate limit") as error:
        provider.generate(provider.CELL_PROMPT, {}, ["F0"], "value")
    assert error.value.code == 429 and "secret" not in str(error.value)
