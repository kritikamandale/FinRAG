"""Opt-in live test. Only the public Berkshire 2024 report is permitted."""
import os

import pytest
from dotenv import load_dotenv

from finrag.index import ROOT, Encoder, Report
from finrag.answers import MISSING, gemini


@pytest.fixture(scope="module")
def report():
    if os.getenv("FINRAG_LIVE") != "1":
        pytest.skip("Set FINRAG_LIVE=1 to use the Gemini API.")
    load_dotenv(ROOT / ".env")
    current = Report(ROOT / "data/berkshire.npz", Encoder())
    assert current.meta["source"] == "berkshire-2024.pdf"
    assert current.meta["sha256"] == "6aa0a501680c50a57e0a1a2e841b46800e1fed828a8a7889d83d8eae7953e4bb"
    return current


@pytest.mark.parametrize("question,expected", [
    ("What were Berkshire Hathaway total revenues in 2024?", ["371,433", "million", "p. 90]"]),
    ("What were Berkshire Hathaway total assets at December 31 2024?", ["1,153,881", "million", "p. 88]"]),
    ("Which hazardous materials is BNSF Railway obligated to transport under its common carrier obligation?",
     ["toxic inhalation", "hazardous", "p. 49]"]),
    ("What was Berkshire Hathaway's actual total revenue for fiscal 2035?", [MISSING]),
])
def test_live(report, question, expected):
    answer = gemini(question, report.search(question), report.meta["parents"])
    print(question, answer)
    assert all(s.lower() in answer.lower() for s in expected)
