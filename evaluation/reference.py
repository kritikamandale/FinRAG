"""Reference labels from a separate PDFium read of issuer PDFs. No app imports."""

import json
from decimal import Decimal as D
from itertools import combinations
from pathlib import Path

# PDF page, current revenue, comparative revenue and after-tax result, in source units
data = {
    "akzo": [
        (161, 31486, 24214, 2901),
        (173, 38021, 31486, 3351),
        (173, 39616, 38021, 4266),
        (189, 40912, 39616, 4295),
        (93, 35992, 40693, 19738),
    ],
    "berger": [
        (263, 8761.78, 6817.59, 832.95),
        (159, 10567.84, 8761.78, 860.40),
        (208, 11198.92, 10567.84, 1169.82),
        (204, 11544.71, 11198.92, 1182.81),
        (202, 11880.25, 11544.71, 1128.02),
    ],
    "nerolac": [
        (311, 6369.35, 5074.25, 343.15),
        (321, 7542.73, 6369.35, 468.47),
        (321, 7801.44, 7542.73, 1175.86),
        (339, 7822.97, 7801.44, 1109.33),
        (339, 8051.91, 7822.97, 575.84),
    ],
    "sirca": [
        (129, 20002.49, 14318.36, 2772.33),
        (159, 26774.94, 20002.49, 4610.67),
        (177, 31172.03, 26774.94, 5143.36),
        (179, 37399.52, 31172.03, 4905.67),
        (131, 49248.41, 37367.93, 6501.84),
    ],
    "shalimar": [
        (142, 35809.60, 32556.12, -6423.33),
        (179, 48555, 35819.33, -3614.56),
        (193, 534.91, 483.81, -73.85),
        (188, 599.06, 534.91, -80.16),
        (190, 575.63, 599.81, -64.95),
    ],
    "indigo": [
        (89, 90597.48, 72332.47, 8404.80),
        (135, 107333.43, 90597.48, 13193.94),
        (181, 130608.58, 107333.43, 14882.83),
        (203, 134067.29, 130608.58, 14216.47),
        (189, 140501.68, 134067.29, 14760.77),
    ],
}
asian = [
    (150, 16254.59, 3084.81),
    (190, 17330.58, 4195.33),
    (416, 15868.21, 5557.69),
    (223, 15793.92, 3709.71),
    (233, 15384.05, 4394.69),
]


def reference(k):
    import pypdfium2 as pdf

    path = Path("data/reference/" + k + ".ref")
    if not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        with pdf.PdfDocument(Path("data/paints/source") / (k + ".pdf")) as doc:
            pages = []
            for page in doc:
                text = page.get_textpage()
                pages.append(text.get_text_bounded())
                text.close()
                page.close()
        path.write_text("\f".join(pages), encoding="utf8")
    return path.read_text(encoding="utf8").split("\f")


labels = {}


def check(k, p, values):
    raw = reference(k)[p - 1].replace(",", "")
    for v in values:
        assert (str(abs(v)) if isinstance(v, int) else f"{abs(v):.2f}") in raw, (
            k,
            p,
            v,
        )


for c, rows in data.items():
    for y, (p, r, b, n) in enumerate(rows, 2022):
        k = f"{c}-{y}"
        check(k, p, [r, b, n])
        scale = (
            10
            if c == "akzo"
            else 100
            if c in ("sirca", "indigo") or (c == "shalimar" and y <= 2023)
            else 1
        )
        r, b, n = map(lambda x: D(str(x)), (r, b, n))
        labels[k] = (
            p,
            {
                "revenue": r / scale,
                "PAT": n / scale,
                "revenue growth": 100 * (r - b) / b,
                "net profit margin": 100 * n / r,
            },
        )
for y, (p, m, n) in enumerate(asian, 2022):
    k = f"asian-{y}"
    check(k, p, [m, n])
    labels[k] = (p, {"PAT": D(str(n)), "raw materials": D(str(m))})
cases = []


def add(category, question, keys, metric):
    expected = [
        dict(
            key=k,
            page=labels[k][0],
            metric=metric,
            value=str(labels[k][1][metric]),
            unit="%"
            if metric in ("revenue growth", "net profit margin")
            else "INR crore",
        )
        for k in keys
    ]
    cases.append(
        dict(category=category, question=question, keys=keys, expected=expected)
    )


for i, k in enumerate(
    [
        k
        for k in labels
        if k.startswith("asian")
        or int(k[-4:]) >= 2024
        or k in ("indigo-2022", "indigo-2023")
    ]
):
    metric = "PAT" if i % 2 else "raw materials" if k.startswith("asian") else "revenue"
    add(
        "fact",
        "What was "
        + ("standalone " if k in ("indigo-2022", "indigo-2023") else "")
        + metric
        + " in FY"
        + k[-4:]
        + "?",
        [k],
        metric,
    )
for i, k in enumerate(
    [
        k
        for k in labels
        if not k.startswith("asian") and int(k[-4:]) >= 2023 and k != "indigo-2023"
    ][:20]
):
    metric = "revenue growth" if i % 2 else "net profit margin"
    add("ratio", "Calculate " + metric + " for FY" + k[-4:] + ".", [k], metric)
for c in ["berger", "akzo", "sirca", "nerolac", "shalimar"]:
    for y, m in [(2022, "revenue"), (2023, "PAT"), (2024, "net profit margin")]:
        add(
            "multi-year",
            f"Compare {m} from FY{y} to FY{y + 2}.",
            [f"{c}-{j}" for j in range(y, y + 3)],
            m,
        )
for i, (a, b) in enumerate(combinations(data, 2)):
    m = ["revenue", "PAT", "net profit margin"][i % 3]
    add("cross-company", f"Compare {m} in FY2026.", [a + "-2026", b + "-2026"], m)
for c, phrase in [
    ("akzo", "powder coatings"),
    ("akzo", "raw material prices"),
    ("akzo", "decorative paints"),
    ("asian", "wood coatings"),
    ("asian", "powder coatings"),
    ("berger", "input costs"),
    ("berger", "automotive coatings"),
    ("berger", "wood coatings"),
    ("indigo", "decorative paints"),
    ("indigo", "wood coatings"),
    ("nerolac", "powder coatings"),
    ("nerolac", "automotive coatings"),
    ("shalimar", "raw material prices"),
    ("shalimar", "input costs"),
    ("sirca", "wood coatings"),
]:
    k = c + "-2026"
    hits = [
        i + 1
        for i, page in enumerate(reference(k))
        if phrase in " ".join(page.lower().split())
    ]
    assert hits
    cases.append(
        dict(
            category="narrative",
            question="What does the report disclose about " + phrase + "?",
            keys=[k],
            phrase=phrase,
            pages=hits,
        )
    )
for q in [
    "Forecast revenue next year",
    "What was the stock price tomorrow?",
    "Revenue FY2031",
    "Q2 revenue",
    "Revenue in USD",
    "What is profit?",
    "Revenue per ticket",
    "Which stock should I buy?",
    "Indigo consolidated revenue in FY22",
    "What is the best colour for a kitchen?",
]:
    cases.append(
        dict(category="unsupported", question=q, keys=["asian-2026"], expected=[])
    )
assert len(cases) == 100
for i, case in enumerate(cases, 1):
    case.update(id=i, split="heldout" if i % 5 == 0 else "development")
for split in ["development", "heldout"]:
    Path("evaluation/" + split + ".json").write_text(
        json.dumps([r for r in cases if r["split"] == split], indent=2)
    )
