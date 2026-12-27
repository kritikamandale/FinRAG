from finrag.paints import BASE, URLS, read, save, ROOT
from finrag.ratios import calculate, FORMULAS


def coverage():
    report = {}
    for basis in ["consolidated", "standalone"]:
        report[basis] = {}
        for k in sorted(URLS):
            rows = read(BASE / "facts" / f"{k}.json")
            if not any(r["basis"] == basis for r in rows):
                continue
            counts = report[basis]
            for m in FORMULAS:
                counts.setdefault(m, dict(calculated=0, reported=0, missing=[]))
                try:
                    result = calculate(rows, k, basis, m)
                    counts[m]["calculated" if result["formula"] else "reported"] += 1
                except (ArithmeticError, StopIteration):
                    counts[m]["missing"].append(k)
    return report


if __name__ == "__main__":
    save(ROOT / "evaluation/coverage.json", coverage())
