"""Offline matched comparison. Never count missing responses as passes."""

import json
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parents[1] / "evaluation"


def load(name):
    rows = json.loads((BASE / name).read_text(encoding="utf8"))
    items = {r["id"]: r for r in rows}
    if len(rows) != len(items):
        raise ValueError(f"Duplicate cases in {name}")
    return items


def compare(mode):
    original = load(f"{mode}.json")
    current = load(f"langchain-{mode}.json")
    cases = load("questions.json")
    if not original.keys() == current.keys() == cases.keys():
        raise ValueError(f"Incomplete {mode} run. Resume remaining questions.")
    for i in cases:
        if original[i]["fingerprint"] != current[i]["fingerprint"]:
            raise ValueError(f"{mode} Q{i} changed model, reference or statement metadata")
    lines = [f"## {mode.title()}", "", "Metric | N | Before | LangChain", "---|---:|---:|---:"]
    for metric in original[1]["metrics"]:

        def values(index):
            return [index[i]["metrics"][metric] for i in sorted(cases)]

        a, b = values(original), values(current)
        if [v is None for v in a] != [v is None for v in b]:
            lines.append(f"{metric} | — | Changed denominator | Inspect traces")
            continue
        a, b = ([v for v in seq if v is not None] for seq in (a, b))
        if a:
            fmt = ".3f" if metric == "mrr" else ".1%"
            lines.append(f"{metric} | {len(a)} | {mean(a):{fmt}} | {mean(b):{fmt}}")
    regressions = [
        i for i in cases if original[i]["metrics"]["correct"] and not current[i]["metrics"]["correct"]
    ]
    changed = [i for i in cases if original[i]["candidates"] != current[i]["candidates"]]
    different = [i for i in cases if original[i]["answer"] != current[i]["answer"]]
    lines.extend(
        [
            "",
            f"Cases that went from correct to incorrect · {regressions or 'none'}",
            "",
            f"Changed top-five candidates · {changed or 'none'}",
            "",
            f"Changed scored answer text · {different or 'none'}",
            "",
        ]
    )
    return lines


if __name__ == "__main__":
    lines = [
        "# LangChain matched comparison",
        "",
        "The same 50 selected-report questions, reference answers and statement inputs are used in both runs. "
        "The live comparison also requires identical configured Gemini model names. "
        "The [metric definitions](RAG_EVALUATION_REPORT.md) apply to both columns. "
        "The runner scores structured retrieval, selection, calculation and citation rendering before any presentation-only comparison lines. "
        "The full request pipeline is checked separately in tests/test_langchain.py.",
        "",
    ]
    for mode in ("local", "gemini"):
        lines.extend(compare(mode))
    (BASE / "LANGCHAIN_COMPARISON.md").write_text("\n".join(lines), encoding="utf8")
