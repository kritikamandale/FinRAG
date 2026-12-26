"""Manually transcribed physical pages and signed values. No retrieval imports."""

import json
import re
from decimal import Decimal as D
from functools import lru_cache
from pathlib import Path

import pymupdf


@lru_cache
def document(key):
    return json.loads(Path(f"data/pages/{key}.json").read_text())


cases = []


def add(category, question, spec, op=None):
    refs = []
    keys = []
    for cell in spec.split(";"):
        key, *parts = cell.split()
        if key not in keys:
            keys.append(key)
        if not parts:
            continue
        page, val, *words = parts
        metric = " ".join(words)
        with pymupdf.open(
            Path("data" if key == "berkshire-2024" else "data/library") / (key + ".pdf")
        ) as doc:
            raw = doc[int(page) - 1].get_text(sort=True)
        amount = f"{abs(D(val)):,}"
        token = (
            r"\(\s*" + re.escape(amount) + r"\s*\)"
            if val.startswith("-")
            else r"(?<![\d,(])" + re.escape(amount) + r"(?![\d,)])"
        )
        assert re.search(token, raw), (cell, amount)
        assert key[-4:] in raw, cell
        refs.append(
            dict(
                document_id=key,
                source_document=key + ".pdf",
                year=int(key[-4:]),
                page=int(page),
                metric=metric,
                value=val,
                currency="USD",
                unit="units" if metric == "diluted EPS" else "millions",
            )
        )
    nums = [D(r["value"]) for r in refs]
    unit = "USD " + refs[0]["unit"] if refs else None
    if op:
        a, b = nums
        if op in ("ratio", "percent", "growth"):
            nums = [round(((a - b if op == "growth" else a) * (1 if op == "ratio" else 100)) / b, 2)]
            unit = "×" if op == "ratio" else "%"
        else:
            nums = [abs(a - b) if op == "difference" else a + b]
    cases.append(
        dict(
            id=len(cases) + 1,
            category=category,
            question=question,
            reports=keys,
            company=sorted({document(k)["company"] for k in keys}),
            report_year=sorted({int(k[-4:]) for k in keys}),
            expected_sources=refs,
            operation=op,
            expected_answer=[str(v) for v in nums] or "unavailable",
            unit=unit,
        )
    )


for q, s in [
    ("What was Apple's FY2025 diluted EPS?", "apple-2025 32 7.46 diluted EPS"),
    ("What was Amazon's 2022 net income, including its sign?", "amazon-2022 48 -2722 net income"),
    ("Give Alphabet's FY2023 revenue.", "alphabet-2023 53 307394 revenue"),
    ("How much did Meta report in total assets for FY2022?", "meta-2022 87 185727 total assets"),
    ("What was Costco's FY2021 operating income?", "costco-2021 40 6708 operating income"),
    ("Give Tesla's FY2025 operating cash flow.", "tesla-2025 56 14747 operating cash flow"),
    ("What was Walmart's FY2022 revenue?", "walmart-2022 55 572754 revenue"),
    ("Find Berkshire Hathaway's total liabilities in 2023.", "berkshire-2023 95 499208 total liabilities"),
    ("How much gross profit did NVIDIA earn in FY2024?", "nvidia-2024 150 44301 gross profit"),
    ("What was Coca-Cola's operating income in 2024?", "coke-2024 64 9992 operating income"),
]:
    add("direct", q, s)
for q, s in [
    (
        "Apple FY2025 balance sheet: give cash and cash equivalents.",
        "apple-2025 34 35934 cash and cash equivalents",
    ),
    (
        "Read the signed financing cash flow on Meta's 2024 cash flow statement.",
        "meta-2024 92 -40781 financing cash flow",
    ),
    ("What investing cash flow does Walmart report in FY2025?", "walmart-2025 57 -21379 investing cash flow"),
    (
        "What total debt is shown before the current portion split in Walmart FY2025?",
        "walmart-2025 68 35999 total debt",
    ),
    ("Find operating expenses on Tesla's FY2025 income statement.", "tesla-2025 53 12739 operating expenses"),
    (
        "Find signed capital expenditure on Amazon's FY2025 cash flow statement.",
        "amazon-2025 47 -131819 capital expenditure",
    ),
    (
        "Find the total assets on Berkshire's 2024 consolidated balance sheet.",
        "berkshire-2024 88 1153881 total assets",
    ),
    ("What cost of revenue is shown by Coca-Cola in 2024?", "coke-2024 64 18324 cost of revenue"),
    ("Find signed financing cash flow for Alphabet FY2024.", "alphabet-2024 61 -79733 financing cash flow"),
    (
        "From the income statement give Amazon's FY2022 diluted earnings per share.",
        "amazon-2022 48 -0.27 diluted EPS",
    ),
]:
    add("statement", q, s)
for company, key, year, metric, p, a, t, b in [
    ("Apple", "apple", 2022, "revenue", 32, 394328, 31, 383285),
    ("Amazon", "amazon", 2023, "net income", 50, 30425, 49, 59248),
    ("NVIDIA", "nvidia", 2024, "operating income", 150, 32972, 144, 81453),
    ("Alphabet", "alphabet", 2023, "operating cash flow", 56, 101746, 61, 125299),
    ("Meta", "meta", 2022, "revenue", 88, 116609, 92, 134902),
    ("Berkshire", "berkshire", 2024, "total assets", 88, 1153881, 92, 1222176),
    ("Tesla", "tesla", 2023, "revenue", 51, 96773, 52, 97690),
    ("Costco", "costco", 2022, "total assets", 42, 64166, 43, 68994),
    ("Costco", "costco", 2024, "operating income", 42, 9285, 41, 10383),
    ("Walmart", "walmart", 2024, "revenue", 54, 648125, 53, 680985),
]:
    add(
        "year over year",
        f"Compare {company} {metric} for FY{year} and FY{year + 1}. Give both figures.",
        f"{key}-{year} {p} {a} {metric};{key}-{year + 1} {t} {b} {metric}",
    )
for q, s, op in [
    (
        "Calculate Apple's FY2025 current ratio.",
        "apple-2025 34 147957 current assets;apple-2025 34 165631 current liabilities",
        "ratio",
    ),
    (
        "Find NVIDIA FY2025 gross profit margin.",
        "nvidia-2025 144 97858 gross profit;nvidia-2025 144 130497 revenue",
        "percent",
    ),
    (
        "Calculate Meta FY2024 net profit margin.",
        "meta-2024 89 62360 net income;meta-2024 89 164501 revenue",
        "percent",
    ),
    (
        "Calculate Costco FY2024 operating margin.",
        "costco-2024 42 9285 operating income;costco-2024 42 254453 revenue",
        "percent",
    ),
    (
        "Find Walmart FY2025 debt-to-equity using closing equity.",
        "walmart-2025 68 35999 total debt;walmart-2025 55 91013 shareholders' equity",
        "ratio",
    ),
]:
    add("ratio", q, s, op)
for q, s in [
    (
        "Compare Apple and Amazon FY2024 revenue.",
        "apple-2024 32 391035 revenue;amazon-2024 49 637959 revenue",
    ),
    (
        "Compare Alphabet and Meta FY2024 net income.",
        "alphabet-2024 58 100118 net income;meta-2024 89 62360 net income",
    ),
    (
        "Compare Tesla and NVIDIA FY2025 total assets.",
        "tesla-2025 52 137806 total assets;nvidia-2025 146 111601 total assets",
    ),
    (
        "Compare Costco and Walmart FY2025 operating income.",
        "costco-2025 41 10383 operating income;walmart-2025 53 29348 operating income",
    ),
    (
        "Compare Coca-Cola and Berkshire FY2024 operating cash flow.",
        "coke-2024 67 6805 operating cash flow;berkshire-2024 92 30592 operating cash flow",
    ),
]:
    add("cross company", q, s)
for q, s in [
    (
        "What was the combined FY2025 revenue of Walmart and Costco?",
        "walmart-2025 53 680985 revenue;costco-2025 41 275235 revenue",
    ),
    (
        "Which had higher FY2024 net income, Meta or Amazon, and by how much?",
        "meta-2024 89 62360 net income;amazon-2024 49 59248 net income",
    ),
    (
        "What is the combined FY2023 total assets of Apple and Tesla?",
        "apple-2023 33 352583 total assets;tesla-2023 50 106618 total assets",
    ),
    (
        "Find the absolute difference in operating cash flow between Berkshire and Amazon in FY2025.",
        "berkshire-2025 96 45969 operating cash flow;amazon-2025 47 139514 operating cash flow",
    ),
    (
        "Find the combined FY2024 gross profit of Coca-Cola and NVIDIA.",
        "coke-2024 64 28737 gross profit;nvidia-2024 150 44301 gross profit",
    ),
]:
    add("multi document", q, s, "sum" if "combined" in q else "difference")
for key, q in [
    ("apple-2024", "What was Apple's actual FY2031 revenue?"),
    ("tesla-2023", "What was Tesla's FY2028 net income?"),
    ("amazon-2025", "What was Microsoft's FY2025 total assets?"),
    ("costco-2021", "Give Costco's FY2025 operating income."),
    ("meta-2022", "What was Meta's FY2030 diluted EPS?"),
]:
    add("unavailable", q, key)
Path("evaluation/questions.json").write_text(json.dumps(cases, indent=2))
