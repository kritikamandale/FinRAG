from finrag import research


def test_no_gemini_fabrication(monkeypatch):
    monkeypatch.setattr(
        research.provider,
        "generate",
        lambda *a: [
            {
                "id": "0",
                "quote": "Unsupported statement about a company not present in any report.",
            }
        ],
    )
    assert not research.ask("What risks were disclosed?", ["asian-2026"], True)[
        "sources"
    ]
