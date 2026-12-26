"""Render summary metrics only from completed, uniquely identified cases."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path("evaluation")


def load(name):
    return json.loads((ROOT / name).read_text())


def metric(items, key):
    values = [r["metrics"][key] for r in items if r["metrics"][key] is not None]
    return mean(values) if values else None, len(values)


def fmt(val, name):
    if val is None:
        return "—"
    return f"{val:.3f}" if name == "mrr" else f"{val:.1%}"


def main():
    gold = {r["id"]: r for r in load("questions.json")}
    local = load("local.json")
    live = load("gemini.json")
    assert len(gold) == len(local) == 50
    assert len({r["id"] for r in live}) == len(live)
    complete = len(live) == len(gold)
    lines = [
        "# Expanded financial RAG evaluation",
        "",
        f"Gemini completed {len(live)}/{len(gold)} questions using {live[0]['model']}. Local completed {len(local)}/{len(gold)}. Only completed rows enter each column.",
        "",
        "## Scope",
        "",
        "The [questions](questions.json) cover 30 annual reports from 10 issuers across FY2021–25. The distribution is 10 direct lookups, 10 statement questions, 10 paired years, 5 ratios, 5 cross-company lookups, 5 multi-document calculations and 5 unavailable requests. References were transcribed from this library and checked against physical PDF pages for signed tokens and years. The reference script uses separate arithmetic. Source selection and extraction informed case design. This is an in-library regression suite with known document selections, not a blind or independently annotated test.",
        "",
        "The API and runner share the structured route. The runner reads the same statement metadata directly. Only the question and scoped candidate cells go to Gemini. The model returns IDs and signed values. Python checks all required inputs, calculates and renders citations. An invalid selection yields an abstention. The model column measures exact cell selection before that guard. This does not evaluate free-form Gemini prose, global document discovery, FAISS recall or questions about notes and management discussions.",
        "",
        "## Overall",
        "",
        "Metric | Local | N | Gemini pipeline | N",
        "---|---:|---:|---:|---:",
    ]
    names = {
        "recall": "Recall@5",
        "precision": "Precision@5",
        "mrr": "MRR@5",
        "docs": "Relevant document retrieval",
        "model": "Gemini raw selection",
        "correct": "Answer correctness",
        "numeric": "Numerical accuracy",
        "calculation": "Financial calculations",
        "citation": "Citation correctness",
        "completeness": "Citation completeness",
        "unsupported": "Unsupported input claims",
        "unavailable": "Correct abstentions",
        "scope": "Company/year selection",
        "cross": "All required documents retrieved",
        "units": "Currency, unit and input consistency",
    }
    for k, v in names.items():
        a, n = metric(local, k)
        b, m = metric(live, k)
        lines.append(f"{v} | {fmt(a, k)} | {n} | {fmt(b, k)} | {m}")
    lines.extend(
        [
            "",
            "Scores are macro averages. Each target is a document, physical page, metric and fiscal column. Recall is recovered targets divided by required targets. Precision divides recovered targets by five, including distractors. With one or two relevant cells per question the attainable average is 31.1% on all 45 answerable cases. MRR uses the first matching cell. Document retrieval counts documents with a matching cell. Cross checks require every target document.",
            "",
            "Exact answers require the ordered signed outputs, currency and scale, source inputs and page links, or a correct refusal. Numerical accuracy checks signed outputs on answerable cases. Calculations include the five ratios and five multi-document sums or differences. Citation correctness measures linked expected pages among cited pages. Completeness uses all expected pages. Unsupported rate checks emitted input cells against the references, not arbitrary prose. Scope requires exactly the requested evidence and no out-of-selection candidates. Missing outputs count against answer accuracy and completeness. A dash indicates no applicable observations.",
            "",
            "## Gemini pipeline breakdown",
            "",
            "Each case contributes once to each involved company and filing FY. Unavailable requests are grouped by the selected reports. Percentages exclude inapplicable cases.",
        ]
    )
    for field in ["company", "report_year", "category"]:
        groups = defaultdict(list)
        for r in live:
            val = gold[r["id"]][field]
            for key in val if isinstance(val, list) else [val]:
                groups[key].append(r)
        lines.extend(
            [
                "",
                field.replace("_", " ").title()
                + " | N | Recall | Precision | MRR | Docs | Raw selection | Correct | Numeric | Calc | Citation | Complete | Unsupported | Unavailable | Scope | Cross | Units",
                "---|" + "---:|" * 16,
            ]
        )
        for group, rows in sorted(groups.items()):
            lines.append(f"{group} | {len(rows)} | " + " | ".join(fmt(metric(rows, k)[0], k) for k in names))
    lines.extend(["", "## Exceptions", ""])
    errors = [r for r in live if not r["metrics"]["correct"] or not r["metrics"]["model"]]
    for r in errors:
        lines.append(
            f"* Q{r['id']} · {gold[r['id']]['question']} Raw selection matched = {r['metrics']['model']}. Final answer matched = {r['metrics']['correct']}."
        )
    if not errors:
        lines.append("No discrepancies on completed cases.")
    if not complete:
        lines.append("Pending IDs " + str(sorted(set(gold) - {r["id"] for r in live})))
    lines.extend(
        [
            "",
            "[Gemini traces](gemini.json) · [Local traces](local.json) · [Separate historical Berkshire 2024 benchmark](README.md). The historical 20 examples were used for tuning and have different scope and scoring. No improvement percentage between these suites is justified.",
            "",
        ]
    )
    (ROOT / "RAG_EVALUATION_REPORT.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    main()
