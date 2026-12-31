"""What keeping only FY2024-FY2026 (21 reports instead of 35) would save and cost.

Every reviewed case runs once on the full corpus. A case is lost when an answer cites a report
that the smaller corpus would not hold. Nothing is deleted.
"""

import gzip
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from finrag.paints import BASE, URLS, read, save  # noqa: E402
from finrag.research import ask  # noqa: E402

OLD = {k for k in URLS if int(k[-4:]) < 2024}


def footprint(keys):
    total = 0
    for key in keys:
        total += (BASE / "embeddings" / f"{key}.npy").stat().st_size
        total += sum(len(gzip.compress((BASE / f / f"{key}.json").read_bytes(), 6)) for f in ("chunks", "facts", "text"))
    return round(total / 1e6, 1)


def uses_old(question, keys):
    return any(s["report"] in OLD for s in ask(question, keys)["sources"])


def run():
    folder = ROOT / "evaluation"
    regression = [(c["question"], c["keys"]) for s in ("development", "heldout") for c in read(folder / f"{s}.json")]
    issuers = sorted({k[:-5] for k in URLS})
    trends = [
        (f"{m} FY2022 to FY2026 {b}", [f"{i}-2026"])
        for i in issuers
        for m in ("revenue", "PAT", "EBITDA margin", "ROE", "current ratio")
        for b in ("consolidated", "standalone")
    ]
    sets = dict(regression=regression, five_year_trends=trends)
    lost = {name: dict(cases=len(c), lost=sum(uses_old(*x) for x in c)) for name, c in sets.items()}
    pages = {k: read(BASE / "catalog.json")[k]["pages"] for k in URLS}
    kept = set(URLS) - OLD
    result = dict(
        all_reports=dict(reports=len(URLS), pages=sum(pages.values()), evidence_mb=footprint(URLS)),
        fy2024_to_fy2026=dict(reports=len(kept), pages=sum(pages[k] for k in kept), evidence_mb=footprint(kept)),
        answers_lost=lost,
        note=(
            "FY2023 levels would survive only as comparative columns of the FY2024 filings, without their own "
            "pages, notes or commentary. FY2022 would disappear, and with it FY2023 growth and all average-balance ratios."
        ),
    )
    save(folder / "corpus.json", result)
    print(result)


if __name__ == "__main__":
    run()
