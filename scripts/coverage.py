"""Validate provenance, page links and financial scope on the active public catalog."""

import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

import pymupdf

from finrag.answers import local
from finrag.api import catalog, report, summary
from finrag.finance import financial
from finrag.statements import METRICS
from scripts.evaluate import score

OUT = Path("evaluation")


def main():
    seen = set()
    stats = Counter()
    companies = defaultdict(list)
    coverage = Counter()
    manifest = []
    data = {}
    for key, title, path, index in catalog():
        item = summary(key, title, path, index)
        if not item["year"]:
            continue
        rep = report(index)
        d = rep.data
        doc = d["document"]
        data[path.stem] = d
        assert (
            doc["company"] == title
            and doc["fiscal_year"] == item["year"]
            and doc["source_url"] == item["source"]
        )
        digest = sha256(path.read_bytes()).hexdigest()
        assert digest == doc["sha256"] == rep.meta["sha256"] and digest not in seen
        seen.add(digest)
        rows = rep.meta["rows"]
        assert all(1 <= r["page"] <= item["pages"] and r["document_id"] == path.stem for r in rows)
        assert all(r["parent"] in rep.meta["parents"] for r in rows if r["kind"] == "row")
        sections = {r["statement_type"] for r in rows}
        assert {"income", "balance", "cash flow", "notes", "MD&A"} <= sections, (key, sections)
        with pymupdf.open(path) as pdf:
            for page, table in d["tables"].items():
                assert pdf[int(page) - 1].get_text(sort=True) == table["text"]
        for r in d["facts"]:
            assert r["raw"] in d["tables"][str(r["page"])]["text"]
        facts = [r for r in d["facts"] if r["year"] == item["year"]]
        found = {r["metric"] for r in facts}
        if financial("free cash flow", [d])["used"]:
            found.add("free cash flow")
        coverage.update(found)
        companies[title].append(item["year"])
        stats.update({k: item[k] for k in ("pages", "chunks", "tables", "tableRows")})
        stats.update(dict(cells=len(d["facts"]), warnings=len(rep.meta["warnings"]), flags=len(d["issues"])))
        test = financial("total assets", [d])
        hits = rep.search(f"What were total assets in {item['year']}?")
        answer = local(f"What were total assets in {item['year']}?", hits)
        passed = any(f["raw"] in answer and f"p. {f['page']}]" in answer for f in test["used"])
        stats["legacy"] += int(passed)
        manifest.append(
            dict(
                **doc,
                pages=item["pages"],
                records=item["chunks"],
                tables=item["tables"],
                rows=item["tableRows"],
                metrics=sorted(found),
                missing=sorted(set(METRICS) - found),
                sections=sorted(sections),
                warnings=len(rep.meta["warnings"]),
                issues=d["issues"],
                legacy_asset_smoke=passed,
            )
        )
    qs = json.loads((OUT / "questions.json").read_text())
    assert {k for c in qs for k in c["reports"]} == set(data)
    for case in qs:
        result = financial(case["question"], [data[k] for k in case["reports"]])
        assert score(case, result)["correct"], case["id"]
    print(stats)
    (OUT / "expanded-library.json").write_text(json.dumps(manifest, indent=2))
    lines = [
        "# Public dataset audit",
        "",
        "Original library · 6 companies, 11 reports, 1,452 pages, 5,780 records, 135 tables and 1,707 row records. All originals remain in place.",
        "",
        f"Active library · {len(companies)} companies and {len(seen)} unique annual PDFs with {stats['pages']:,} pages, {stats['chunks']:,} searchable records, {stats['tables']:,} table parents and {stats['tableRows']:,} row records. The {stats['cells']:,} normalized statement cells include comparative years and are an additional lookup layer over these filings. Counts exclude demo, uploads, staged files and historical basic indexes.",
        "",
        "## Fiscal coverage",
        "",
        "Company | Indexed FY | Missing within 2021–25",
        "---|---|---",
    ]
    for title, years in companies.items():
        lines.append(
            f"{title} | {', '.join(map(str, sorted(years)))} | {', '.join(map(str, sorted(set(range(2021, 2026)) - set(years)))) or 'None'}"
        )
    lines.extend(
        [
            "",
            "Annual coverage varies. Tesla 2022 was set aside because of extensive exhibits. Walmart 2023 failed the layout screen. Microsoft, JPMorgan Chase, Reliance, TCS and Infosys are outside the approved catalog. Financial sector and non-US coverage remain limited. All approved reports use USD. Fiscal endpoints differ even for the same FY label.",
            "",
            "## Statement coverage",
            "",
            "Count of reports with at least one supported current-year row. Free cash flow uses the calculated definition. A gap can mean a different presentation, an ambiguous row or an undisclosed total.",
            "",
            "Metric | Reports",
            "---|---:",
        ]
    )
    lines.extend(f"{m} | {coverage[m]} / {len(seen)}" for m in METRICS)
    lines.extend(
        [
            "",
            "## Validation",
            "",
            f"Each PDF digest matches its index and metadata. Page bounds, parent references, raw statement page text, extracted tokens and source URLs were checked. Every report has indexed records tagged for income, balance sheet, cash flow, notes and management discussion. Tags are heuristic. The original local semantic answer path reproduced the current-year asset amount and citation on {stats['legacy']}/{len(seen)} reports against the extracted statement reference. This separate smoke test does not independently validate statement parsing.",
            "",
            f"There are {stats['warnings']:,} extraction warnings and {stats['flags']:,} statement review flags. Multiple warnings may refer to one page and prose may trigger numeric warnings. See the [source and gap manifest](expanded-library.json) for individual URLs, publisher metadata, hashes, coverage gaps and review items. Publication dates are left null where unverified. PDF creation time is recorded separately.",
            "",
        ]
    )
    (OUT / "DATASET_AUDIT.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    main()
