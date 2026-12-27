from finrag.research import ask


def test_mixed_scope():
    q = "Compare profitability of Asian Paints and Berger over the last three years"
    numeric = ask(q, ["sirca-2026"])
    result = ask(q + " and explain why", ["sirca-2026"])
    assert result["kind"] == "mixed" and len(result["results"]) == 6
    assert result["results"] == numeric["results"]
    assert {s["kind"] for s in result["sources"]} == {"passage", "row"}
    for s in result["sources"]:
        assert s["report"].split("-")[0] in ("asian", "berger")
        assert f"[{s['report']} p. {s['page']}]" in result["answer"]


def test_conflicting_explanation():
    for tail in [
        "explain why Berger declined",
        "explain FY2023",
        "explain stock price prediction",
    ]:
        assert not ask("Asian Paints revenue and " + tail, ["asian-2026"])["sources"]
