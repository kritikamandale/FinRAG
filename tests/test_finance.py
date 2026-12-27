from decimal import Decimal

from finrag.extract import borderless, parse_table
from finrag.statements import analyze, measure, number, period_type


def test_values():
    assert number("(1,234.70)") == Decimal("-1234.70")
    for v in ("(2", "1,2", "—", "", "0.3%", "(-2)"):
        assert number(v) is None
    assert number("0") == 0
    assert measure("EUR in thousands", "USD") == ("EUR", "thousands")
    assert measure("USD and GBP in millions") == (None, "millions")
    assert (
        period_type("Q2 2023") == "quarter" and period_type("six months ended") == "YTD"
    )


def test_headers():
    h = ["metric", "2024", "2023"]
    records, _ = parse_table(
        [h, ["A", "1", ""], h, ["B", "(10)", "2"]], "caption", 3, "p3"
    )
    assert len(records) == 2 and records[0]["values"]["2023"] == ""
    page = "Consolidated Balance Sheets\n(in millions)\n2024 2023\nCash and cash equivalents 50 40\nOther 5 6\nTotal current assets 55 46"
    other = (
        page.replace("Sheets", "Sheets (continued)")
        .replace("Cash and cash equivalents", "Current liabilities")
        .replace("current assets", "liabilities")
    )
    result = analyze(
        dict(pages=[page, other, other.replace("2024 2023", "")], report_currency="USD")
    )
    assert [
        r["page"] for r in result["facts"] if r["metric"] == "total liabilities"
    ] == [2, 2]
    assert any("Page 3" in s for s in result["issues"])
    assert not borderless(page.replace("(in", "Quarter (in"), 1)[0]
