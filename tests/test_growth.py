"""Levels, growth, changes, units and follow-ups. Figures are the ones printed in the filings."""

import json
from decimal import Decimal

import pytest

from evaluation import operations as gold
from finrag.conversation import Scope, resolve, scope_for
from finrag.research import ask


def figures(question, reports=("asian-2025",)):
    answer = ask(question, list(reports))
    return [(r["metric"], round(Decimal(r["value"]), 4), r["unit"]) for r in answer["results"]], answer["answer"]


def talk(*questions, report="asian-2026"):
    context = None
    for question in questions:
        resolved, keys = resolve(question, [report], context)
        answer = ask(resolved, keys)
        scope = scope_for(resolved, keys, answer)
        context = Scope(**scope) if scope else context
    return [(r["report"], r["basis"], r["metric"], round(Decimal(r["value"]), 4), r["unit"]) for r in answer["results"]]


# Asian Paints FY2025 annual report, page 223: PBT, finance costs and depreciation for FY2025 and FY2024.
EBITDA = Decimal("5103.07") + Decimal("227.02") + Decimal("1026.34")
EBITDA_BEFORE = Decimal("7347.77") + Decimal("205.17") + Decimal("853.00")
GROWTH = round(100 * (EBITDA / EBITDA_BEFORE - 1), 4)
CHANGE = EBITDA - EBITDA_BEFORE


@pytest.mark.parametrize(
    "question",
    [
        "What was EBITDA growth in FY2025",
        "What was the percentage movement in EBITDA FY2025",
        "EBITDA yoy",
        "By what percentage did EBITDA fall in FY2025?",
        "EBITDA growth FY2024 to FY2025",
        "Did FY2025 EBITDA contract or expand, and by what percentage?",
        "FY2025 “EBITDA” growth",
    ],
)
def test_percentage_movement_is_a_percentage(question):
    assert figures(question)[0] == [("EBITDA growth", GROWTH, "%")]


@pytest.mark.parametrize(
    "question,scale,unit",
    [
        ("How many crore did EBITDA change in FY2025?", 1, "INR crore"),
        ("FY2025 EBITDA rupee change", 1, "INR crore"),
        ("EBITDA absolute difference FY2024 and FY2025 in lakh", 100, "INR lakh"),
        ("EBITDA change in million FY2025", 10, "INR million"),
        ("FY2025 EBITDA change in Rs crore, not in lakh", 1, "INR crore"),
    ],
)
def test_absolute_movement_is_an_amount(question, scale, unit):
    rows, text = figures(question)
    assert rows == [("EBITDA change", CHANGE * scale, unit)]
    assert f"= {CHANGE * scale:+,.4f} {unit}" in text


@pytest.mark.parametrize(
    "question,reason",
    [
        ("FY2025 EBITDA change", "percentage growth or the absolute change"),
        ("Did EBITDA drop in FY2025?", "percentage growth or the absolute change"),
        ("FY2025 EBITDA growth in crore", "Growth is a percentage"),
        ("FY2025 EBITDA margin growth", "percentage points"),
        ("FY2026 EBITDA growth vs FY2024", "consecutive"),
        ("FY2025 EBITDA, not in ₹", "monetary unit"),
        ("FY2025 revenue growth and EBITDA change", "percentage growth or the absolute change"),
        ("FY2025 revenue growth and FY2026 EBITDA growth", "one fiscal period"),
        ("FY2025/27 revenue growth", "fiscal-year span"),
        ("EBITDA growth from FY2026 to FY2025", "earlier fiscal year first"),
        ("FY2025 adjusted EBITDA growth", "No verified adjustment schedule"),
        ("FY2025 EBITDA divided by revenue growth", ""),
        ("FY2025 EBITDA zigzag", "not recognised in a figures question: zigzag"),
    ],
)
def test_unclear_movement_asks_back_and_shows_no_figure(question, reason):
    rows, text = figures(question)
    assert not rows and reason in text


def test_each_metric_keeps_its_own_operation_and_unit():
    rows, _ = figures("FY2025 EBITDA growth, revenue amount in lakh and PAT rupee change")
    assert rows == [
        ("EBITDA growth", GROWTH, "%"),
        ("revenue", Decimal("3390562"), "INR lakh"),
        ("PAT change", Decimal("3709.71") - Decimal("5557.69"), "INR crore"),
    ]
    rows, _ = figures("FY2025 growth in revenue, EBITDA and PAT")
    assert [r[0] for r in rows] == ["revenue growth", "EBITDA growth", "PAT growth"]


def test_margin_moves_in_percentage_points():
    rows, _ = figures("FY2025 net profit margin percentage point change")
    now, before = (100 * Decimal(p) / Decimal(r) for p, r in (("3709.71", "33905.62"), ("5557.69", "35494.73")))
    assert rows == [("net profit margin change", round(now - before, 4), "percentage points")]


def test_issuer_ebitda_is_quoted_and_never_mixed_with_the_calculated_one():
    rows, _ = figures("FY2025 issuer-reported EBITDA and EBITDA")
    assert dict((m, v) for m, v, _ in rows) == {"issuer-reported EBITDA": Decimal("6578.82"), "EBITDA": EBITDA}
    rows, text = figures("FY2025 issuer-reported EBITDA", ["sirca-2025"])
    assert not rows and "calculated from PBT" in text


def test_growth_from_a_loss_is_refused_but_the_change_is_shown():
    rows, text = figures("FY2025 PBT growth", ["shalimar-2025"])
    assert not rows and "zero or negative" in text
    assert figures("FY2025 PBT rupee change", ["shalimar-2025"])[0] == [
        ("PBT change", Decimal("-80.16") - Decimal("-73.85"), "INR crore")
    ]


def test_follow_ups_keep_company_year_basis_operation_and_unit():
    start = "Show Asian Paints consolidated FY2025 EBITDA percentage movement."
    assert talk(start, "What about FY2026?")[0][:3] == ("asian-2026", "consolidated", "EBITDA growth")
    assert [r[0] for r in talk(start, "Add Berger")] == ["asian-2025", "berger-2025"]
    assert {r[2] for r in talk(start, "Add Berger", "Only Berger", "Switch to standalone basis")} == {"EBITDA growth"}
    assert talk(start, "What about its rupee change in million?", "And FY2026?") == [
        ("asian-2026", "consolidated", "EBITDA change", Decimal("10712.7"), "INR million")
    ]
    assert talk(start, "What about revenue?")[0][2] == "revenue growth"
    assert talk(start, "And inventory?")[0][2] == "inventory"
    assert talk(start, "And EBITDA margin?")[0][2] == "EBITDA margin"


def test_follow_up_operation_reaches_every_metric():
    start = "Show FY2025 revenue, EBITDA and PAT."
    names = ["revenue growth", "EBITDA growth", "PAT growth"]
    assert [r[2] for r in talk(start, "What about percentage movement for all in FY2026?")] == names
    assert talk(start, "What about percentage movement for both?") == []


@pytest.mark.parametrize(
    "follow",
    ["Add Sirca FY2026", "Add Berger growth", "Only Berger, not Asian Paints", "Remove Asian Paints and add Indigo"],
)
def test_follow_up_with_an_unusable_qualifier_never_drops_it(follow):
    assert talk("Show Asian Paints and Berger consolidated FY2025 revenue.", follow) == []


def test_follow_up_context_round_trips_and_is_validated():
    question = "FY2025 EBITDA rupee change in lakh"
    scope = scope_for(question, ["asian-2025"], ask(question, ["asian-2025"]))
    assert scope["metrics"] == ["EBITDA change"] and scope["scale"] == "lakh"
    with pytest.raises(ValueError):
        resolve("And FY2026?", ["asian-2025"], Scope(**{**scope, "metrics": ["bitcoin change"]}))


@pytest.mark.parametrize("part", range(3))
def test_reviewed_question_set(part):
    data = json.loads(gold.GOLD.read_text(encoding="utf8"))
    assert not gold.failures(data, part, 3)


def test_every_movement_was_proven_against_the_pdfs():
    summary = json.loads(gold.GOLD.with_name("operations_pdf.json").read_text(encoding="utf8"))["summary"]
    assert summary["both_amounts_found_on_cited_page"] == summary["recomputed_equal"] == summary["answers"] > 1900
