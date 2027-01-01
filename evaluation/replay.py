"""Offline check of previously accepted Gemini quotations after routing changes."""

from unittest.mock import patch

from evaluation.narrative import ROOT, ask, digest, norm, page_text, read, save


def replay(row):
    def select(template, payload, ids, field):
        assert payload["question"] == row["question"]
        return [
            {
                "id": next(i for i in ids if quote in payload["evidence"][i]),
                field: quote,
            }
            for quote in row["quotes"]
        ]

    with patch("finrag.provider.generate", side_effect=select) as model:
        answer = ask(row["question"], [row["key"]], True)
    hits = answer["sources"]
    assert [s["page"] for s in hits] == row["pages"], row["key"]
    assert [s["text"] for s in hits] == row["quotes"], row["key"]
    for hit in hits:
        assert hit["report"] == row["key"]
        assert f"[{hit['report']} p. {hit['page']}]" in answer["answer"]
    return dict(
        key=row["key"],
        question=row["question"],
        provider_stage=model.called,
        quotations=len(hits),
        pdfium_matches=sum(
            norm(s["text"]) in page_text(s["report"], s["page"]) for s in hits
        ),
    )


if __name__ == "__main__":
    directory = ROOT / "evaluation"
    files = [
        directory / f"{name}_gemini.json" for name in ("narrative", "blind", "final", "fresh", "fresh2", "fresh3", "fresh4")
    ]
    checks = [replay(row) for path in files for row in read(path)]
    save(
        directory / "replay.json",
        dict(
            inputs={
                p.name: digest(p)
                for p in [
                    *files,
                    ROOT / "finrag/research.py",
                    ROOT / "finrag/provider.py",
                ]
            },
            checks=checks,
        ),
    )
    print(
        len(checks),
        sum(r["provider_stage"] for r in checks),
        sum(r["quotations"] for r in checks),
        sum(r["pdfium_matches"] for r in checks),
    )
