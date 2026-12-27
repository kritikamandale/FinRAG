import pymupdf
import pytest

from finrag.answers import MISSING, evidence, local, verify
from finrag.extract import chunks, parse_table
from finrag.index import Encoder, Report, build


@pytest.fixture(scope="module")
def PDF(tmp_path_factory):
    from scripts.make_sample import create

    path = tmp_path_factory.mktemp("pdf") / "fixture.pdf"
    create(path)
    return path


@pytest.fixture(scope="module")
def encoder():
    return Encoder()


@pytest.fixture(scope="module")
def report(PDF, encoder, tmp_path_factory):
    path = tmp_path_factory.mktemp("snapshots") / "demo.npz"
    build(PDF, path, encoder)
    return Report(path, encoder)


@pytest.mark.parametrize(
    "question,want",
    [
        ("What was revenue in 2025?", "FY 2025 = 150"),
        ("Net profit in 2024?", "FY 2024 = 40"),
        ("Net profit in FY2025?", "FY 2025 = 60"),
        ("Operating expenses in 2023?", "FY 2023 = 70"),
    ],
)
def test_lookup(report, question, want):
    hits = report.search(question, 3)
    assert len(hits) == 3
    answer = local(question, hits)
    assert want in answer and "USD millions" in answer and "[PDF p. 2]" in answer


def test_text(report):
    q = "Why did sales grow?"
    answer = local(q, report.search(q))
    assert "existing distributors" in answer and "p. 1" in answer


def test_table(report):
    assert len(report.meta["parents"]) == 1
    assert all(
        "150" not in row["text"] for row in report.meta["rows"] if row["kind"] == "text"
    )
    hits = report.search("Revenue", 100)
    assert len(hits) == 5
    assert (
        sum(
            "Metric |" in v["text"]
            for v in evidence(hits, report.meta["parents"]).values()
        )
        == 1
    )


@pytest.mark.parametrize(
    "q",
    [
        "Revenue forecast 2026?",
        "Net profit 1999?",
        "Dividends?",
        "Revenue 2025 and 2028?",
    ],
)
def test_missing(report, q):
    assert local(q, report.search(q)) == MISSING


def test_baseline(PDF, tmp_path, encoder):
    meta = build(PDF, tmp_path / "base.npz", encoder, True)
    assert not meta["parents"] and any("150" in r["text"] for r in meta["rows"])


def test_blank(tmp_path, encoder):
    doc = pymupdf.open()
    doc.new_page()
    doc.save(tmp_path / "empty.pdf")
    doc.close()
    with pytest.raises(ValueError, match="No searchable"):
        build(tmp_path / "empty.pdf", tmp_path / "empty.npz", encoder)


def test_headers():
    assert not parse_table([["", "2024", "2024"], ["Profit", "10", "20"]], "", 1, "x")[
        0
    ]


def test_borderless():
    from finrag.extract import borderless

    text = (
        "Statement (dollars in millions)\n2024   2023\nEnergy:\n"
        "Sales  10  9\nOther  4  2\n14 11\nTotal revenues 14 11\nNet income 5 (1)"
    )
    rows, _, rest = borderless(text, 3)
    assert rows[0]["label"] == "Energy: Sales"
    assert rows[-1]["label"] == "Net income"
    assert rows[-1]["values"]["2023"] == "(1)"
    assert "Sales" not in rest
    assert not borderless(text.replace("in millions", ""), 3)[0]


def test_chunks(encoder):
    result = list(chunks("one two three four five six", encoder.tokenizer, 4, 2))
    assert result == ["one two three four", "three four five six"]


@pytest.mark.parametrize(
    "header",
    [
        "Jan 26, 2025 Jan 28, 2024",
        "(in millions, except par value per share amounts) 2025 2024",
    ],
)
def test_annual_header_layouts(header):
    from finrag.extract import borderless

    statement = "Balance sheet\n" + (
        "" if header.startswith("(") else "(in millions)\n"
    )
    rows, _, _ = borderless(
        statement + header + "\nCash 25 10\nOther 5 4\nTotal assets 30 14", 2
    )
    assert rows[-1]["values"] == {"2025": "30", "2024": "14"}
    assert "in millions" in rows[-1]["caption"]


def test_validation():
    records = {"E1": {"text": "FY 2025 revenue 150", "page": 2}}
    assert verify([dict(claim="Sales 150", id="E9")], records) == MISSING
    assert verify([dict(claim="Sales 300", id="E1")], records) == MISSING
    assert verify([dict(claim="Revenue 150", id="E1")], records).endswith("[PDF p. 2]")


def test_mock_gemini(monkeypatch, report):
    from langchain_core.messages import AIMessage
    from langchain_core.runnables import RunnableLambda

    from finrag import answers, provider

    def fake(prompt, **kwargs):
        assert "Revenue" in prompt.to_string()
        assert kwargs["response_mime_type"] == "application/json"
        assert (
            "E2" in kwargs["response_json_schema"]["items"]["properties"]["id"]["enum"]
        )
        return AIMessage(content='[{"id":"E2","claim":"Revenue 150"}]')

    monkeypatch.setattr(provider, "client", lambda *_: RunnableLambda(fake))
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    result = answers.gemini(
        "Revenue?", report.search("Revenue?"), report.meta["parents"]
    )
    assert result == "Revenue 150 [PDF p. 2]"
