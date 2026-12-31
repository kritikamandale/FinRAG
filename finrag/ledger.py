"""Reviewed statement anchors for the pinned FY22–26 layouts."""

import re
from decimal import Decimal

from .paints import BASE, NAMES, URLS, AnnualReport, digest, read, save
from .sectors import anchors
from .disclosures import supplements

SCALE = dict(
    crore=Decimal(1),
    lakh=Decimal(".01"),
    million=Decimal(".1"),
    billion=Decimal("100"),
    thousand=Decimal(".0001"),
)
AMT = r"(?:[-−]?\d[\d,]*(?:\.\d+)?|\(\d[\d,]*(?:\.\d+)?\)|[-–—])"
PAIR = re.compile(rf"(?<!\S)({AMT})\s+({AMT})(?:\s+[A-Za-z]+){{0,2}}$")
PL = {
    "revenue": r"revenue from operations",
    "raw materials": r"cost of (raw )?materials?( and components)? consumed",
    "employee expenses": r"employee benefits? expense",
    "finance costs": r"finance costs?",
    "depreciation": r"^(?:\(\w\) |\d\. )?depreciation(?:,|\s+and)\s+amorti[sz]ation",
    "PBT": r"(?:profi?t|loss|profit/\(loss\)) before tax",
    "PAT": r"(?:profi?t|loss|profit/\(loss\)) (?:after tax|for the year)",
    "other income": r"other income",
    "total income": r"total income",
    "total expenses": r"total expenses",
    "purchases": r"purchases? of (?:traded goods|stock.in.trade)",
    "inventory change": r"changes in stock|changes in inventories|\(increase\)/decrease in inventories",
    "EBITDA": r"earnings? before interest, tax, depreciation and amortisation",
}
BS = {
    "total assets": r"total (?:- )?assets|^total (?=\d)",
    "total liabilities": "total liabilities",
    "current assets": r"total current assets(?! excluding)",
    "current liabilities": "total current liabilities(?! excluding)",
    "equity": r"sub-total-equity|total equity(?! and| attributable)",
    "inventory": r"inventories",
    "receivables": r"trade receivables",
    "cash": r"cash and cash equivalents",
    "micro dues": r"(?:dues of |dues to |^-)micro (?:and |enterprises)",
    "other dues": r"(?:creditors other than|dues other than|dues to trade payables other than)",
}
CF = {
    "operating cash flow": "net cash.*operating activ",
    "capex": "(?:payments for )?(?:purchase|acquisition) of (?:property|fixed assets)",
}


def clean(line):
    return re.sub(
        r"\s+",
        " ",
        re.sub(r"(\S+)(?: \1){3,}(?= |$)", r"\1", re.sub(r"[.⋯…]{2,}", " ", line)),
    ).strip()


def amount(s):
    if s is None:
        return None
    cleaned = s.strip()
    if cleaned.lower() in ("", "-", "–", "—", "nil", "n/a", "na", "not applicable"):
        return None
    val = Decimal(cleaned.strip("()").replace(",", "").replace("−", "-")) * (
        -1 if cleaned.startswith("(") else 1
    )
    return Decimal(0) if val == 0 else val


def records(key, pages, meta):
    solo, group = anchors(key)
    for anchor in sorted({solo, group}):
        basis = "standalone" if anchor == solo else "consolidated"
        head = pages[anchor]["text"][:900].lower()
        unit_match = re.search("crore|lakh|million|thousand", head)
        if not unit_match:
            raise ValueError(f"Missing unit in statement header for {key} ({basis})")
        unit = unit_match[0]
        assert (
            str(meta["year"]) in head
            or meta["title"][-7:] in head
            or "mar ‘" + key[-2:] in head
        ) and ("consolidated" in head or basis == "standalone"), key
        found = {}

        def take(metric, i, line, section, label=None):
            s = clean(line)
            m = PAIR.search(s)
            if not m:
                return
            for n, raw in enumerate(m.groups()):
                value = amount(raw)
                if value is None:
                    continue
                found.setdefault(
                    (metric, n),
                    dict(
                        report=key,
                        company=meta["name"],
                        year=meta["year"],
                        period=meta["year"] - n,
                        basis=basis,
                        section=section,
                        page=pages[i]["page"],
                        side=pages[i]["side"],
                        text=line,
                        original=label or s[: m.start()].strip(),
                        metric=metric,
                        raw=raw,
                        value=str(value),
                        currency="INR",
                        unit=unit,
                        crore=str(value * SCALE[unit]),
                        url=meta["url"],
                        comparative=bool(n),
                        restated="restated" in pages[i]["text"].lower(),
                    ),
                )

        for i in range(anchor - 2, anchor + 6):
            p = pages[i]
            section, patterns = (
                ("Profit and loss", PL)
                if i == anchor
                else ("Balance sheet", BS)
                if i < anchor
                else ("Cash flows", CF)
            )
            if i == anchor - 2 and not key.startswith("asian") and key != "sirca-2024":
                continue
            if i > anchor and "operating activ" not in clean(p["text"].lower()):
                continue
            part = (
                "current liabilities"
                if key.startswith("asian") and i == anchor - 1
                else ""
            )
            lines = p["text"].splitlines()
            for idx, line in enumerate(lines):
                s = clean(line).lower()
                if not s:
                    continue
                if i < anchor:
                    for name in [
                        "non-current assets",
                        "current assets",
                        "equity",
                        "non-current liabilities",
                        "current liabilities",
                    ]:
                        if re.fullmatch(r"(?:\(\w\) |\d\. )?" + name, s):
                            part = name
                    if re.fullmatch(
                        r"(?:report\s+)?(?:\(?\w+\) )?(?:(?:long|short) term )?borrowings .*", s
                    ) and part.endswith("liabilities"):
                        take(part.split()[0] + " borrowings", i, line, section)
                    if (
                        part in ("current assets", "current liabilities", "equity")
                        and PAIR.match(s)
                        and idx + 1 < len(lines)
                        and re.match(
                            r"(?i)total|(?:3\.\s*|\(3\) )non current assets|(?:\(2\) )?liabilities|non-current",
                            lines[idx + 1],
                        )
                    ):
                        take(part, i, line, section, part + " subtotal")
                if (
                    patterns is CF
                    and s.startswith("purchase of property")
                    and not PAIR.search(s)
                ):
                    for last in range(idx + 1, min(idx + 4, len(lines))):
                        if re.search(
                            r"(?i)proceeds|sale of|interest|investment", lines[last]
                        ):
                            break
                        if PAIR.search(clean(lines[last])):
                            take("capex", i, "\n".join(lines[idx : last + 1]), section)
                            break
                if (
                    patterns is BS
                    and re.search(BS["other dues"], s)
                    and not PAIR.search(s)
                    and idx + 1 < len(lines)
                ):
                    nxt = clean(lines[idx + 1])
                    if PAIR.search(nxt) and not re.search(r"(?i)^(?:total|other|current|lease|borrowings)", nxt):
                        take("other dues", i, line + "\n" + lines[idx + 1], section)
                for metric, rx in patterns.items():
                    if metric == "receivables" and part == "non-current assets":
                        continue
                    if re.search(rx, s) and not re.search(
                        "comprehensive|statement of|attributable|before exceptional|excluding|other than.*receivables",
                        s,
                    ):
                        take(metric, i, line, section)
                        break
        if key.startswith("asian"):
            for j in range(anchor + 20, min(anchor + 65, len(pages))):
                lines = pages[j]["text"].splitlines()
                for n, line in enumerate(lines):
                    if (
                        "other operating revenue" in line.lower()
                        and n + 1 < len(lines)
                        and re.match(r"(?i)Total \d", lines[n + 1])
                    ):
                        take(
                            "revenue",
                            j,
                            lines[n + 1],
                            "Revenue from operations note",
                            "Total revenue from operations",
                        )
        end = group - 2 if anchor != group else len(pages)
        for j in range(anchor + 6, end):
            lines = pages[j]["text"].splitlines()
            for idx, line in enumerate(lines):
                if re.search(r"(?i)advertisement (?:and|&) sales promotion", line):
                    take(
                        "advertising and sales promotion",
                        j,
                        line,
                        "Other expenses note",
                    )
                if (
                    key.startswith("akzo")
                    and basis == "standalone"
                    and re.search(
                        "(?i)inventory turnover ratio|trade payables turnover ratio",
                        line,
                    )
                ):
                    cols = re.findall(r"(?<!\S)\d{1,3},\d{3}(?= |$)", line)
                    if len(cols) != 4:
                        continue
                    metric = (
                        "COGS" if "inventory" in line.lower() else "total purchases"
                    )
                    combined = "\n".join(lines[idx : idx + 3])
                    if not re.search(
                        "cost of goods sold" if metric == "COGS" else "total purchase",
                        " ".join(
                            re.sub(
                                r"[0-9,.%()]+",
                                " ",
                                combined.lower().replace("not applicable", ""),
                            ).split()
                        ),
                    ):
                        continue
                    take(
                        metric,
                        j,
                        " ".join(cols[:2]),
                        "Analytical ratios note",
                        metric + " numerator",
                    )
                    for n in range(2):
                        found[metric, n]["text"] = combined
        yield from found.values()
        yield from supplements(key, pages, meta, basis)


def build(only=None):
    catalog = (
        read(BASE / "catalog.json")
        if only is not None and (BASE / "catalog.json").exists()
        else {}
    )
    seen = set()
    for key in sorted(URLS):
        if only is not None and key not in only:
            continue
        loader = AnnualReport(key)
        data = read(BASE / "text" / f"{key}.json")
        assert data["sha256"] == loader.meta["sha256"] and data["sha256"] not in seen
        seen.add(data["sha256"])
        c, y = key.split("-")
        name = "JSW Dulux Limited" if key == "akzo-2026" else NAMES[c]
        ps = data["pages"]
        compact = re.sub("[^a-z]", "", "".join(p["text"] for p in ps).lower())
        assert name.lower().replace(" ", "") in compact, key
        meta = dict(
            **loader.meta,
            id=key,
            name=name,
            issuer=c,
            year=int(y),
            title=f"{name} Annual Report {int(y) - 1}-{y[-2:]}",
            type="Annual report",
            **read(BASE.parents[1] / "scripts/filings.json")[key],
            pages=ps[-1]["page"],
            basis="standalone"
            if anchors(key)[0] == anchors(key)[1]
            else "consolidated and standalone",
        )
        rows = list(records(key, ps, meta))
        save(BASE / "facts" / f"{key}.json", rows)
        meta["ledger_hash"] = digest(BASE / "facts" / f"{key}.json")
        meta["text_hash"] = digest(BASE / "text" / f"{key}.json")
        catalog[key] = dict(
            **meta, tableRows=len(rows), tables=len(set(r["page"] for r in rows))
        )
        primary = {
            r["metric"]: r["raw"]
            for r in rows
            if not r["comparative"] and r["basis"] == meta["basis"].split()[0]
        }
        print(
            key,
            len(rows),
            *[
                primary.get(m, "?")
                for m in (
                    "revenue",
                    "PAT",
                    "PBT",
                    "raw materials",
                    "current assets",
                    "current liabilities",
                    "operating cash flow",
                    "equity",
                )
            ],
        )
    save(BASE / "catalog.json", catalog)


if __name__ == "__main__":
    build()
