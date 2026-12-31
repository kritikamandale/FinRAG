import numpy as np
import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableLambda

from finrag import provider
from finrag.research import encoder


def test_encoder_is_a_langchain_embedding():
    enc = encoder()
    assert isinstance(enc, Embeddings)
    assert len(enc.embed_query("sales")) == 384
    assert np.allclose(enc.embed_documents(["sales"]), enc.encode(["sales"]))


def test_safe_rate_limit(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "example-only")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")

    def fail(*args, **kwargs):
        raise RuntimeError("429 secret payload")

    monkeypatch.setattr(provider, "client", lambda *_: RunnableLambda(fail))
    with pytest.raises(provider.ProviderError, match="rate limit") as error:
        provider.generate(provider.CELL_PROMPT, {}, ["F0"], "value")
    assert error.value.code == 429 and "secret" not in str(error.value)
