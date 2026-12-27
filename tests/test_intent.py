from finrag.research import ask, plan


def test_intent():
    p = plan(
        dict(
            question="Could you compare Asian Paints and Berger reveneu growth over the last three years?",
            keys=["asian-2026"],
        )
    )["intent"]
    assert p.metrics == ("revenue growth",) and len(p.reports) == 6 and p.route == "row"
    assert ("reveneu", "revenue") in p.corrections
    assert (
        len(ask("compair financial reports", ["asian-2026", "berger-2026"])["results"])
        == 8
    )
    assert ask("top line", ["asian-2026"])["results"][0]["metric"] == "revenue"


def test_clarification():
    for q in [
        "Compare performance",
        "Compare margin",
        "Standalone and consolidated revenue",
        "revenue FY2035",
    ]:
        a = ask(q, ["berger-2026"])
        assert not a["sources"] and "Insufficient evidence" in a["answer"]
    assert not ask("forecast reveneu", ["berger-2026"])["results"]
