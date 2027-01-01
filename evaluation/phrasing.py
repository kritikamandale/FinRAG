"""The commentary questions in four phrasings, because people name the company and the year.

    python -m evaluation.phrasing [0-3]
"""

import json
import sys

from evaluation.narrative import SETS, norm
from finrag.paints import ROOT, read, save
from finrag.research import ask

NAMES = dict(asian="Asian Paints", berger="Berger", nerolac="Kansai Nerolac", indigo="Indigo Paints",
             akzo="Akzo Nobel", shalimar="Shalimar", sirca="Sirca")  # fmt: skip


def written(report, question, form):
    """The question and the selected report. In forms 2 and 3 another report is selected on purpose."""
    name, year, body = NAMES[report[:-5]], report[-4:], question.rstrip("?")
    return [
        (question, report),
        (f"{body} in FY{year}?", report),
        (f"For {name} FY{year}: {question}", "asian-2026"),
        (f"{body} at {name} in FY{year}?", "asian-2026"),
    ][form]


def run(form):
    out = dict(answered=0, answerable=0, refused=0, unanswerable=0)
    for questions, _, year in SETS.values():
        for issuer, page, question, needed in read(ROOT / "evaluation" / f"{questions}.json"):
            report = issuer + year
            text, selected = written(report, question, form)
            sources = ask(text, [selected])["sources"]
            if page is None:
                out["unanswerable"] += 1
                out["refused"] += not sources
            else:
                out["answerable"] += 1
                shown = [norm(s["text"]) for s in sources if s["report"] == report and s["page"] == page]
                out["answered"] += all(any(norm(part) in text for text in shown) for part in needed)
    return dict(example=written("berger-2025", "Why did costs fall?", form)[0], **out)


if __name__ == "__main__":
    forms = [int(a) for a in sys.argv[1:]] or range(4)
    results = [run(form) for form in forms]
    if len(results) == 4:
        save(ROOT / "evaluation/phrasing.json", results)
    print(json.dumps(results, indent=1))
