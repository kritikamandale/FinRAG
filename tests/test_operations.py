import json
import logging

from finrag import provider
from finrag.research import ask, facts
from scripts import refresh


def test_diagnostics(caplog, monkeypatch):
    def select(*args, **kwargs):
        provider.usage_log.get().append({"tokens": {"total_tokens": 37}})
        return []

    monkeypatch.setattr(provider, "generate", select)
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        ask("What risks were disclosed?", ["asian-2026"], True)
    line = next(
        r.getMessage()
        for r in caplog.records
        if r.getMessage().startswith("finrag_trace")
    )
    data = json.loads(line.split(" ", 1)[1])
    assert "risks" not in line and "asian-2026" not in line
    assert data["tokens"] == 37 and data["retrieval"][0]["matches"] > 0
    assert data["outcome"] == "abstained" and "verify" in data["stages_ms"]


def test_cache_isolation():
    a = ask("Revenue", ["asian-2026"])
    a["results"][0]["inputs"][0]["raw"] = "changed"
    hits = facts.cache_info().hits
    b = ask("Revenue", ["asian-2026"])
    assert facts.cache_info().hits > hits
    assert b["results"][0]["inputs"][0]["raw"] != "changed"


def test_incremental(monkeypatch):
    original = refresh.valid
    monkeypatch.setattr(
        refresh,
        "valid",
        lambda path, expected: (
            False if path.name == "asian-2026.faiss" else original(path, expected)
        ),
    )
    assert refresh.changes() == {"asian-2026": ["index"]}


def test_isolated_refresh(tmp_path, monkeypatch):
    import shutil
    from finrag import ledger, paint_index, paints

    key = "akzo-2026"
    base = tmp_path / "data/paints"
    (base / "source").mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    shutil.copyfile(
        paints.ROOT / "scripts/filings.json", tmp_path / "scripts/filings.json"
    )
    for ext in ["pdf", "json"]:
        shutil.copyfile(
            paints.BASE / "source" / f"{key}.{ext}", base / "source" / f"{key}.{ext}"
        )
    expected = paints.read(paints.BASE / "facts" / f"{key}.json")
    for module in (paints, refresh, paint_index, ledger):
        monkeypatch.setattr(module, "BASE", base)
    monkeypatch.setattr(refresh, "URLS", {key: paints.URLS[key]})
    refresh.run(True)
    assert paints.read(base / "facts" / f"{key}.json") == expected
    assert refresh.changes() == {}
    stamp = (base / "indexes" / f"{key}.faiss").stat().st_mtime_ns
    refresh.run(True)
    assert (base / "indexes" / f"{key}.faiss").stat().st_mtime_ns == stamp
