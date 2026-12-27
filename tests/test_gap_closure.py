"""Regression tests for FinRAG gap-closure fixes (Phases 2–9)."""

from decimal import Decimal
import json
import logging

import pytest

from finrag import ledger
from finrag.conversation import Scope, resolve, scope_for
from finrag.intent import normalize, repair
from finrag.paints import BASE, read
from finrag.ratios import calculate
from finrag.research import ask, basis_compatible, plan, verify


# --- Phase 2: Query understanding ---


def test_repair_preserves_valid_morphological_forms():
    for word in ("margins", "expense", "compared", "ratios", "revenues", "leveraged", "liquidity"):
        assert repair(word) == word
    q, changes = normalize("What factors supported the outlook for improving margins?")
    assert "margins" in q and changes == ()
    _, changes_exp = normalize("Asian Paints employee benefit expense FY2025")
    assert changes_exp == ()
    _, changes_cmp = normalize("Asian Paints revenue compared to Berger FY2025")
    assert changes_cmp == ()
    assert repair("reveneu") == "revenue"
    assert repair("inventroy") == "inventory"


@pytest.mark.parametrize(
    "question",
    [
        "Asian Paints debt to equity FY2025",
        "What was the debt-to-equity ratio of Asian Paints in FY2025?",
        "Tell me the debt/equity of Asian Paints for 2025.",
        "How leveraged was Asian Paints in FY2025?",
        "Asian Paints d/e FY2025",
    ],
)
def test_debt_to_equity_paraphrases_resolve_consistently(question):
    p = plan(dict(question=question, keys=["asian-2026"], cloud=False))
    assert p["kind"] == "row"
    assert p["metrics"] == ["debt to equity"]
    assert p["keys"] == ["asian-2025"]
    assert p["basis"] == "consolidated"


@pytest.mark.parametrize(
    "question",
    [
        "What is Asian Paints' profitability?",
        "How profitable is Asian Paints?",
        "What percentage of its revenue becomes net profit?",
    ],
)
def test_profitability_paraphrases_resolve_to_net_profit_margin(question):
    p = plan(dict(question=question, keys=["asian-2026"], cloud=False))
    assert p["kind"] == "row"
    assert p["metrics"] == ["net profit margin"]
    assert p["keys"] == ["asian-2026"]


def test_metric_alias_priority_and_unsupported_metrics():
    assert plan(dict(question="Asian Paints return on equity for FY2025", keys=["asian-2026"]))["metrics"] == ["ROE"]
    assert plan(dict(question="Asian Paints gross profit margin FY2025", keys=["asian-2026"]))["metrics"] == ["gross margin"]
    assert plan(dict(question="Asian Paints acid test ratio FY2025", keys=["asian-2026"]))["metrics"] == ["quick ratio"]
    assert plan(dict(question="Asian Paints depreciation and amortisation FY2025", keys=["asian-2026"]))["metrics"] == ["depreciation"]

    op_margin = plan(dict(question="Asian Paints operating profit margin FY2025", keys=["asian-2026"]))
    assert op_margin["kind"] == "none" and op_margin["metrics"] == []
    assert "EBIT margin" in op_margin["intent"].clarification

    liq = plan(dict(question="What is the liquidity of Asian Paints in FY2025?", keys=["asian-2026"]))
    assert liq["kind"] == "none" and "current ratio" in liq["intent"].clarification

    for unsupported in ("Asian Paints total debt FY2025", "Asian Paints return on assets FY2025"):
        res = plan(dict(question=unsupported, keys=["asian-2026"]))
        assert res["kind"] == "none"


def test_explanatory_metric_question_routes_to_passage():
    q = "What offset the benefit of declining crude oil prices for raw material costs?"
    p = plan(dict(question=q, keys=["nerolac-2025"], cloud=False))
    assert p["kind"] == "passage"
    ans = ask(q, ["nerolac-2025"])
    assert any(s["report"] == "nerolac-2025" and s["page"] == 7 for s in ans["sources"])


# --- Phase 3: Company and financial-year resolution ---


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Asian Paints revenue FY2024-25", ["asian-2025"]),
        ("Asian Paints revenue FY 2024-25", ["asian-2025"]),
        ("Asian Paints revenue 2024-25", ["asian-2025"]),
        ("Asian Paints revenue FY24-25", ["asian-2025"]),
        ("Berger PAT FY2022 to FY2026", [f"berger-{y}" for y in range(2022, 2027)]),
        ("Compare Asian Paints FY2024 with Berger Paints FY2025 revenue", ["asian-2024", "berger-2025"]),
        ("Asian Paints revenue in FY2024 and Berger revenue in FY2025", ["asian-2024", "berger-2025"]),
        ("Compare FY2024 Asian Paints and FY2025 Berger revenue", ["asian-2024", "berger-2025"]),
        ("Compare Asian Paints FY2023 and FY2024 with Berger FY2025 revenue", ["asian-2023", "asian-2024", "berger-2025"]),
        ("Compare Asian Paints and Berger in FY2024 and FY2025", ["asian-2024", "asian-2025", "berger-2024", "berger-2025"]),
        ("Compare Akzo Nobel FY2025 and JSW Dulux FY2026 revenue", ["akzo-2025", "akzo-2026"]),
    ],
)
def test_issuer_year_pairing_and_fy_spans(question, expected):
    p = plan(dict(question=question, keys=["asian-2026"], cloud=False))
    assert not p["invalid"], p
    assert p["keys"] == expected


def test_partial_year_binding_and_negated_basis():
    partial = plan(dict(question="Compare Asian Paints FY2024 with Berger revenue", keys=["asian-2026"]))
    assert partial["invalid"] and partial["kind"] == "none"
    assert "fiscal year" in partial["intent"].clarification.lower()

    excl = plan(dict(question="Asian Paints revenue FY2025 excluding standalone", keys=["asian-2026"]))
    assert not excl["invalid"] and excl["basis"] == "consolidated" and excl["kind"] == "row"

    not_cons = plan(dict(question="Berger revenue FY2025, not consolidated, standalone", keys=["berger-2026"]))
    assert not not_cons["invalid"] and not_cons["basis"] == "standalone" and not_cons["kind"] == "row"

    conflict = plan(dict(question="Asian Paints standalone vs consolidated revenue FY2025", keys=["asian-2026"]))
    assert conflict["invalid"] and conflict["kind"] == "none"


# --- Phase 4: Reporting-basis & evidence validation ---


def test_basis_compatible_rejects_opposite_and_missing_basis():
    assert not basis_compatible({"text": "Revenue grew strongly."}, "consolidated")
    assert not basis_compatible({"basis": "standalone", "text": "Standalone P&L"}, "consolidated")
    assert not basis_compatible(
        {
            "basis": "report",
            "text": "The Company concluded the year with revenue of 1,405.02 Crores on a consolidated basis.\nOn Standalone Basis\nParticulars FY2024-25 FY2025-26",
        },
        "standalone",
    )
    assert not basis_compatible(
        {
            "basis": "report",
            "text": "Revenue from operations 1,40,501.68 Gross margin 46.52%",
        },
        "standalone",
        prev_text="Summary\nOn a consolidated basis\nParticulars FY2024-25 FY2025-26",
    )
    # Report-wide disclosure remains compatible with both bases.
    assert basis_compatible(
        {"basis": "report", "text": "Demand improved across decorative coatings in FY2026."},
        "standalone",
    )
    assert basis_compatible(
        {"basis": "report", "text": "Demand improved across decorative coatings in FY2026."},
        "consolidated",
    )


def test_indigo_standalone_mixed_excludes_consolidated_leakage():
    res = ask("Indigo standalone revenue FY2026 and explain why", ["indigo-2026"])
    assert res["kind"] == "mixed"
    assert res["results"][0]["basis"] == "standalone"
    for s in res["sources"]:
        assert "1,405.02 crores on a consolidated basis" not in s["text"].lower()
        assert "1,40,501.68" not in s["text"]
        assert basis_compatible(s, "standalone") or s["page"] == 35
    with pytest.raises(ValueError):
        verify(
            {
                "basis": "standalone",
                "sources": [
                    {
                        "report": "indigo-2026",
                        "page": 35,
                        "side": 0,
                        "basis": "consolidated",
                        "text": "Revenue from operations",
                    }
                ],
            }
        )


# --- Phase 5: Financial metric interpretation ---


def test_metric_interpretation_distinguishes_ranking_from_better():
    low_de = ask("Which company had the lowest debt to equity in FY2025?", ["asian-2025"])
    assert "Lowest available individual year" in low_de["answer"]
    assert "Interpretation note" in low_de["answer"]
    assert "not automatically better" in low_de["answer"]

    high_opex = ask("Which company had the highest operating expenses in FY2025?", ["asian-2025"])
    assert "Highest available individual year" in high_opex["answer"]
    assert "Interpretation note" in high_opex["answer"]

    ambig = ask("Which company had better debt to equity in FY2025?", ["asian-2025"])
    assert ambig["kind"] == "none" and not ambig["results"]
    assert "context" in ambig["answer"].lower()


# --- Phase 6: Multi-step synthesis ---


def test_mixed_synthesis_does_not_pollute_basis_or_hide_uncovered_reports():
    res = ask("Asian Paints revenue FY2026 and tell me why", ["asian-2026"])
    assert res["kind"] == "mixed"
    assert "Related disclosures" in res["commentary"]
    assert "do not establish causation" in res["commentary"]
    assert res["results"][0]["metric"] == "revenue"
    # Paired issuers in mixed query preserve exact issuer-year set.
    paired = ask(
        "Compare Asian Paints FY2024 and Berger FY2025 revenue and explain why",
        ["sirca-2026"],
    )
    assert paired["kind"] == "mixed"
    assert [r["report"] for r in paired["results"]] == ["asian-2024", "berger-2025"]


# --- Phase 7: Conversational context ---


def test_conversation_add_remove_filter_window_basis_and_unrelated_reset():
    ctx = Scope(reports=["asian-2026", "berger-2026"], metrics=["revenue"], basis="consolidated")
    assert resolve("Now include Nerolac", ["sirca-2026"], ctx)[1] == ["asian-2026", "berger-2026", "nerolac-2026"]
    assert resolve("Remove Berger", ["sirca-2026"], ctx)[1] == ["asian-2026"]
    assert resolve("Only Asian Paints", ["sirca-2026"], ctx)[1] == ["asian-2026"]
    assert resolve("Show only the previous three years", ["sirca-2026"], ctx)[1] == [
        "asian-2024",
        "asian-2025",
        "asian-2026",
        "berger-2024",
        "berger-2025",
        "berger-2026",
    ]
    assert resolve("Switch to standalone", ["sirca-2026"], ctx) == (
        "revenue standalone",
        ["asian-2026", "berger-2026"],
    )
    # Unrelated questions must not inherit stale context.
    assert resolve("What is the weather today?", ["sirca-2026"], ctx) == (
        "What is the weather today?",
        ["sirca-2026"],
    )
    assert resolve("Indigo cash conversion cycle FY2025", ["sirca-2026"], ctx) == (
        "Indigo cash conversion cycle FY2025",
        ["sirca-2026"],
    )
    # Context-dependent metric must not rewrite "performed better" to "highest".
    de_ctx = Scope(reports=["asian-2026", "berger-2026"], metrics=["debt to equity"], basis="consolidated")
    q_de, _ = resolve("Which one performed better?", ["sirca-2026"], de_ctx)
    assert not q_de.startswith("highest")


def test_conversation_focus_report_tracks_biggest_decline_and_year():
    res = ask("Compare revenue of Asian Paints from FY2024 to FY2026", ["asian-2026"])
    sc = Scope(**scope_for("Compare revenue of Asian Paints from FY2024 to FY2026", ["asian-2026"], res))
    assert sc.focus_report is not None
    q, keys = resolve("Explain the biggest decline", ["sirca-2026"], sc)
    assert keys == [sc.focus_report] and "decline" in q
    q_yr, keys_yr = resolve("What did management say about that year?", ["sirca-2026"], sc)
    assert keys_yr == [sc.focus_report] and "management" in q_yr


# --- Phase 8: Extraction reliability & calculation guards ---


def test_ledger_amount_missing_values_and_negative_zero():
    for missing in ("", "   ", "-", "–", "—", "Nil", "N/A", "na", "Not Applicable", None):
        assert ledger.amount(missing) is None
    assert ledger.amount("0") == Decimal("0")
    assert ledger.amount("(0)") == Decimal("0") and not ledger.amount("(0)").is_signed()
    assert ledger.amount("(1,234.50)") == Decimal("-1234.50")


def test_isolated_ledger_fixes_shalimar_asian_and_nerolac():
    for k in ("shalimar-2024", "shalimar-2025", "shalimar-2026"):
        pages = read(BASE / "text" / f"{k}.json")["pages"]
        meta = read(BASE / "catalog.json")[k]
        rows = list(ledger.records(k, pages, meta))
        for b in ("consolidated", "standalone"):
            assert Decimal(calculate(rows, k, b, "depreciation")["value"]) > 0
            assert calculate(rows, k, b, "EBITDA")["formula"]
            assert calculate(rows, k, b, "operating expenses")["formula"]

    ap_pages = read(BASE / "text" / "asian-2023.json")["pages"]
    ap_meta = read(BASE / "catalog.json")["asian-2023"]
    ap_rows = list(ledger.records("asian-2023", ap_pages, ap_meta))
    assert Decimal(calculate(ap_rows, "asian-2023", "consolidated", "debt to equity")["value"]) > 0


def test_ratios_rejects_conflicting_duplicates_and_non_positive_equity():
    rows = read(BASE / "facts" / "nerolac-2026.json")
    rev = next(r for r in rows if r["basis"] == "consolidated" and not r["comparative"] and r["metric"] == "revenue")
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        calculate([rev, {**rev, "value": "9999", "crore": "9999"}], "nerolac-2026", "consolidated", "revenue")

    de_rows = ask("debt to equity", ["nerolac-2026"])["results"][0]["inputs"]
    neg_eq = [{**r, "value": "-10", "crore": "-10"} if r["metric"] == "equity" else r for r in de_rows]
    with pytest.raises(ArithmeticError):
        calculate(neg_eq, "nerolac-2026", "consolidated", "debt to equity")


# --- Phase 9: Non-sensitive error logging ---


def test_retrieve_logs_non_sensitive_error_on_failure(caplog, monkeypatch):
    from finrag import research

    def boom(*args, **kwargs):
        raise ValueError("secret internal path or text")

    monkeypatch.setattr(research, "source", boom)
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        res = research.retrieve(dict(kind="row", keys=["asian-2026"], basis="consolidated", depth=1, q="revenue"))
    assert res["docs"] == {"asian-2026": []}
    assert any("retrieval_error type=ValueError" in r.getMessage() for r in caplog.records)
    assert all("secret" not in r.getMessage() and "asian-2026" not in r.getMessage() for r in caplog.records)
