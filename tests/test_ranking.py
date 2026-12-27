import pytest

from finrag import ranking
from finrag.research import ask


def test_bm25_and_fusion():
    lex = ranking.BM25(
        [{"text": "cost cost costs"}, {"text": "sales"}, {"text": "cost sales growth"}]
    )
    assert lex.rank({"cost"}, {0, 2}) == [0, 2]
    assert lex.rank({"cost"}, {2}) == [2]
    assert ranking.fusion([1, 2], [2, 3]).most_common(1)[0][0] == 2


def test_local_reranker(monkeypatch):
    monkeypatch.setenv("FINRAG_RANKING", "neural")
    if not ranking.model():
        pytest.skip("Install ONNX reranker")
    scores = ranking.neural(
        "what caused lower margins?",
        [
            "Margins fell due to higher raw material costs.",
            "Meeting attendance was recorded.",
        ],
    )
    assert scores[0] > scores[1]
    assert ask("What risks were disclosed?", ["asian-2026"])["sources"]
