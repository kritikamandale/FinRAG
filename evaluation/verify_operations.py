"""Check growth and change answers against the original PDFs, without using the engine's ledger.

A second PDF reader (pdfium) must find the current and the comparative amount side by side on the
cited page, on the line that carries the cited label. The answer is then recomputed from those
printed strings. The comparative amount is also compared with the previous year's own filing.

    python evaluation/verify_operations.py [part parts]      check, optionally one slice of the reports
    python evaluation/verify_operations.py merge parts       combine the slices into operations_pdf.json
"""

import json
import re
import sys
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pypdfium2  # noqa: E402

from finrag.paints import BASE, URLS  # noqa: E402
from finrag.research import ask  # noqa: E402

OUT = Path(__file__).with_name("operations_pdf.json")
METRICS = [
    "revenue", "PBT", "PAT", "EBIT", "EBITDA", "raw materials", "employee expenses", "finance costs",
    "depreciation", "inventory", "receivables", "payables", "total assets", "operating cash flow", "capex",
]  # fmt: skip
CRORE = {"crore": Decimal(1), "lakh": Decimal("0.01"), "lakhs": Decimal("0.01"), "million": Decimal("0.1"), "thousand": Decimal("0.0001")}


@lru_cache(maxsize=1)
def document(report):
    return pypdfium2.PdfDocument(BASE / "source" / f"{report}.pdf")


@lru_cache(maxsize=64)
def text_page(report, page):
    return document(report)[page - 1].get_textpage()


def boxes(report, page, text):
    """Position of every whole occurrence of a printed string."""
    found = []
    tp = text_page(report, page)
    search = tp.search(text, match_case=True)
    while hit := search.get_next():
        start, count = hit
        around = tp.get_text_range(max(start - 1, 0), count + (2 if start else 1))
        core = around[1:] if start else around
        before, after = (around[0] if start else " "), core[count:][:1]
        if not re.match(r"[\d,.]", before) and not re.match(r"[\d,]", after or " "):
            rects = [tp.get_charbox(i) for i in range(start, start + count)]
            found.append((min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects)))
    return found


def aligned(a, b):
    return min(a[3], b[3]) - max(a[1], b[1]) > 0.4 * min(a[3] - a[1], b[3] - b[1])


def printed(now, before):
    """Both columns on one printed line, current year first, with the row label to their left."""
    report, page = now["report"], now["page"]
    words = sorted(set(re.findall(r"[A-Za-z]{3,}", now["original"])), key=len, reverse=True)
    labels = [box for word in words[:4] for box in boxes(report, page, word)]
    for a in boxes(report, page, now["raw"]):
        for b in boxes(report, page, before["raw"]):
            if a != b and aligned(a, b) and b[0] > a[0]:
                near = any(x[0] < a[0] and abs((x[1] + x[3]) / 2 - (a[1] + a[3]) / 2) < 30 for x in labels)
                return True, near
    return False, False


def number(raw):
    digits = Decimal(re.sub(r"[^\d.]", "", raw))
    return -digits if raw.strip().startswith(("(", "-", "−", "–")) else digits


def crore(row):
    return number(row["raw"]) * CRORE[row["unit"]]


def total(metric, rows):
    if metric in ("EBIT", "EBITDA", "payables"):  # Payables are printed in two lines.
        return sum(map(crore, rows))
    return abs(crore(rows[0])) if metric == "capex" else crore(rows[0])


def check(report):
    out = []
    for basis in ("consolidated", "standalone"):
        for words, suffix in (("growth", " growth"), ("absolute change", " change")):
            question = ", ".join(f"{m.lower()} {words}" for m in METRICS) + f" {basis}"
            answer = ask(question, [report])
            for r in answer["results"]:
                metric = r["metric"].removesuffix(suffix)
                year = int(report[-4:])
                now = [i for i in r["inputs"] if i["period"] == year]
                before = [i for i in r["inputs"] if i["period"] == year - 1]
                pairs = list(zip(now, before))
                seen = [printed(a, b) for a, b in pairs]
                x, y = total(metric, now), total(metric, before)
                want = 100 * (x / y - 1) if words == "growth" else x - y
                earlier = None
                if int(report[-4:]) > 2022 and words != "growth":
                    old = ask(f"{metric.lower()} {basis}", [f"{report[:-4]}{year - 1}"])["results"]
                    if old:
                        first = Decimal(old[0]["value"])
                        earlier = str(abs(first) if metric == "capex" else first)
                out.append(
                    dict(
                        report=report, basis=basis, metric=r["metric"], value=r["value"], unit=r["unit"],
                        pages=sorted({i["page"] for i in r["inputs"]}),
                        printed=[[a["raw"], b["raw"]] for a, b in pairs],
                        on_page=len(now) == len(before) > 0 and all(s[0] for s in seen),
                        labelled=all(s[1] for s in seen),
                        recomputed=abs(want - Decimal(r["value"])) < Decimal("0.0001"),
                        comparative=str(y), previous_filing=earlier,
                    )  # fmt: skip
                )
            out += [dict(report=report, basis=basis, metric=m, missing=True) for m in answer["missing"]]
    return out


def main():
    if sys.argv[1:2] == ["merge"]:
        parts = [OUT.with_suffix(f".{i}.json") for i in range(int(sys.argv[2]))]
        rows = [r for p in parts for r in json.loads(p.read_text(encoding="utf8"))]
        for p in parts:
            p.unlink()
        rows.sort(key=lambda r: (r["report"], r["basis"], r["metric"]))
        answered = [r for r in rows if not r.get("missing")]
        linked = [r for r in answered if r["previous_filing"] is not None]
        summary = dict(
            answers=len(answered), abstained=len(rows) - len(answered),
            both_amounts_found_on_cited_page=sum(r["on_page"] for r in answered),
            label_beside_amounts=sum(r["labelled"] for r in answered),
            recomputed_equal=sum(r["recomputed"] for r in answered),
            compared_with_previous_filing=len(linked),
            equal_to_previous_filing=sum(abs(Decimal(r["comparative"]) - Decimal(r["previous_filing"])) < Decimal("0.02") for r in linked),
        )  # fmt: skip
        body = ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
        OUT.write_text(f'{{\n"summary": {json.dumps(summary)},\n"rows": [\n{body}\n]\n}}\n', encoding="utf8", newline="\n")
        print(json.dumps(summary, indent=2))
        return
    part, parts = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1)
    rows = [r for report in sorted(URLS)[part::parts] for r in check(report)]
    OUT.with_suffix(f".{part}.json").write_text(json.dumps(rows), encoding="utf8")
    if parts == 1:
        sys.argv[1:] = ["merge", "1"]
        main()


if __name__ == "__main__":
    main()
