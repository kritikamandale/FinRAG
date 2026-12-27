from evaluation.compare import score


def test_ndcg_distinct_pages():
    row = dict(pages=[3, 3, 7], page=7, required=["abc"], matched=1, supported=3, ms=12)
    assert score(row)["mrr"] == 0.5
    assert round(score(row)["ndcg3"], 3) == 0.631
    assert score(dict(row, pages=[]))["ndcg3"] == 0
