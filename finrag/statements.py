"""Build document-scoped metadata and conservative annual statement facts."""

import re
from decimal import Decimal, InvalidOperation

from .extract import borderless, clean

SCALES = {"units": 1, "thousands": 1000, "millions": 1000000, "billions": 1000000000}
RULES = {
    "income": {
        "revenue": r"total (?:net sales|revenues?)|revenues?|net operating revenues",
        "cost of revenue": r"(?:total )?cost of (?:sales|revenues?|goods sold)|merchandise costs",
        "gross profit": r"gross (?:margin|profit)",
        "operating expenses": r"total operating expenses|operating, selling, general and administrative expenses",
        "operating income": r"income from operations|operating income|operating profit",
        "net income": r"(?:consolidated )?net (?:income|earnings)(?: \(loss\)| including noncontrolling interests)?",
        "diluted EPS": r"diluted(?: (?:net income|earnings) per (?:common )?share.*)?",
    },
    "balance": {
        "total assets": r"total assets",
        "current assets": r"total current assets",
        "total liabilities": r"total liabilities",
        "current liabilities": r"total current liabilities",
        "total debt": r"total debt|total interest-bearing debt",
        "shareholders' equity": r"total (?:\w+ )?(?:stockholders|shareholders|shareowners)['’]? equity|equity attributable to shareowners of the coca-cola company",
        "cash and cash equivalents": r"cash and cash equivalents",
    },
    "cash flow": {
        "operating cash flow": r"(?:net )?cash .*operating activities",
        "investing cash flow": r"(?:net )?cash .*investing activities",
        "financing cash flow": r"(?:net )?cash .*financing activities",
        "capital expenditure": r"(?:purchases of|payments for(?: acquisition of)?|additions to) property,? (?:plant )?and equipment|capital expenditures",
        "free cash flow": r"free cash flow",
    },
}
METRICS = [key for group in RULES.values() for key in group]


def number(value):
    s = clean(value).replace("−", "-")
    if not s or s in {"—", "–", "-", "N/A"}:
        return None
    negative = s.startswith("(") and s.endswith(")")
    if negative:
        s = s[1:-1]
    s = re.sub(r"^(?:USD|EUR|GBP|INR|[$€£₹])\s*", "", s)
    if not re.fullmatch(r"-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", s) or (negative and s.startswith("-")):
        return None
    try:
        return Decimal(s.replace(",", "")) * (-1 if negative else 1)
    except InvalidOperation:
        return None


def measure(caption, default=None):
    currencies = {
        c
        for c, pattern in {
            "USD": r"\bUSD\b|US\$",
            "EUR": r"\bEUR\b|€",
            "GBP": r"\bGBP\b|£",
            "INR": r"\bINR\b|₹",
            "CAD": r"\bCAD\b|C\$",
            "AUD": r"\bAUD\b|A\$",
        }.items()
        if re.search(pattern, caption, re.I)
    }
    scale = re.search(r"\bin (thousands|millions|billions)\b", caption, re.I)
    currency = next(iter(currencies)) if len(currencies) == 1 else None if currencies else default
    return currency, scale[1].lower() if scale else None


def period_type(label):
    if re.search(r"year.to.date|ytd|(?:six|nine|6|9) months", label, re.I):
        return "YTD"
    if re.search(r"quarter|\bQ[1-4]\b|(?:three|3) months", label, re.I):
        return "quarter"
    if re.search(r"\b(annual|fiscal year|years? ended|52 weeks|53 weeks)\b", label, re.I):
        return "annual"
    return "unknown"


def section(raw):
    head = clean(raw)[:260]
    if re.search(r"notes? to (?:the )?(?:consolidated )?financial statements|^note \d+", head, re.I):
        return "notes"
    if re.search(r"item 7\.\s*management.s discussion", clean(raw), re.I) or re.search(
        r"management.s discussion", head, re.I
    ):
        return "MD&A"
    if "parent company" in head.lower():
        return "parent"
    for key, pat in [
        ("balance", "balance sheets?"),
        ("income", "statements? of (?:operations|income|earnings)"),
        ("cash flow", "statements? of cash flows?"),
    ]:
        if any(
            re.fullmatch(r"consolidated " + pat + r"(?:\s*\(continued\))?", clean(line), re.I)
            for line in raw.splitlines()[:14]
        ) and re.search("in (millions|thousands|billions)", head, re.I):
            return key
    return "other"


def enrich(record, doc, page_info):
    page = record["page"]
    ctx = page_info.get(str(page), {})
    caption = record.get("caption", "")
    currency, unit = measure(caption, doc.get("report_currency"))
    label = record.get("label", "")
    period = period_type(caption)
    if ctx.get("category") in RULES and period == "unknown":
        period = "instant" if ctx["category"] == "balance" else "annual"
    if re.search(
        r"shares used|shares outstanding|number of shares|weighted.average shares|employees", label, re.I
    ):
        currency = None
    elif "per share" in label.lower() or (
        label.lower().endswith("diluted") and any("." in v for v in record.get("values", {}).values())
    ):
        unit = "units"
    fields = {
        k: doc.get(k)
        for k in (
            "document_id",
            "company",
            "fiscal_year",
            "report_type",
            "source_url",
            "source_document",
            "period_end",
        )
    }
    fields.update(
        page_number=page,
        content_type=record["kind"],
        section_title=ctx.get("title"),
        statement_type=ctx.get("category", "other"),
        table_title=caption or None,
        currency=currency,
        unit=unit,
        period_type=period,
    )
    if record["kind"] == "row":
        fields["cells"] = [
            dict(
                header=h,
                financial_period=h,
                raw=v,
                value=str(num) if (num := number(v)) is not None else None,
            )
            for h, v in record["values"].items()
        ]
    return fields


def reconcile_assets(doc, tables, facts):
    """Only accept a standalone assets total when two independent checks agree."""
    if any(f["metric"] == "total assets" for f in facts):
        return
    for key, table in tables.items():
        n = int(key)
        other = tables.get(str(n + 1))
        if not other or table["header"] != other["header"] or len(table["header"]) != 2:
            continue
        lines = list(map(clean, table["text"].splitlines()))
        if "ASSETS" not in lines or not re.search("LIABILITIES AND .*EQUITY", other["text"], re.I):
            continue

        def totals(page):
            return re.findall(
                r"^\$ ([\d,]+) \$ ([\d,]+)$", "\n".join(map(clean, page["text"].splitlines())), re.M
            )

        pair = totals(table)
        subtotals = [
            m.groups()
            for line in lines[lines.index("ASSETS") + 1 :]
            if (m := re.fullmatch(r"([\d,]+) ([\d,]+)", line))
        ]
        if (
            len(pair) != 1
            or totals(other) != pair
            or len(subtotals) != 2
            or tuple(table["header"]) in subtotals
        ):
            continue
        if any(number(v) is None for row in subtotals + pair for v in row):
            continue
        if any(number(x) + number(y) != number(z) for x, y, z in zip(*subtotals, pair[0])):
            continue
        base = next((f for f in facts if f["page"] == n + 1 and f["metric"] == "total liabilities"), None)
        if not base or measure(clean(table["text"])[:250], doc["report_currency"]) != (
            base["currency"],
            base["unit"],
        ):
            continue
        for year, value in zip(table["header"], pair[0]):
            facts.append(
                dict(
                    metric="total assets",
                    label="Unlabeled ASSETS total",
                    source_label=f"ASSETS / unlabeled total reconciled to PDF p. {n + 1}",
                    page=n,
                    year=int(year),
                    header=year,
                    raw=value,
                    value=str(number(value)),
                    currency=base["currency"],
                    unit=base["unit"],
                    statement_type="balance",
                    period_type="instant",
                    table_title="Consolidated balance sheets",
                    parent=f"p{n}auto",
                    row_index=None,
                )
            )


def analyze(document):
    doc = dict(document)
    pages = doc.pop("pages")
    facts = []
    info = {}
    issues = []
    tables = {}
    active = None
    for n, raw in enumerate(pages, 1):
        kind = section(raw)
        head = clean(raw)
        if re.search(r"item 7\.\s*management.s discussion", head, re.I):
            kind = "MD&A"
        if re.search(r"^item\s+(?:7a|8|9)\b", head, re.I):
            active = None
        if kind in ("notes", "MD&A"):
            active = kind
        if kind in RULES:
            active = None
        info[str(n)] = dict(
            category=kind if kind != "other" else active or "other",
            title=next((clean(t) for t in raw.splitlines() if len(clean(t)) > 6), f"PDF page {n}")[:140],
        )
        # Explicit debt-note total with two dated amount columns, before the current portion split.
        debt = re.search(r"^Total debt\s+([\d,]+)\s+([\d,]+)$", "\n".join(map(clean, raw.splitlines())), re.M)
        if debt and "Less amounts due within one year" in head and "in millions" in head.lower():
            years = re.findall(r"January 31, (20\d\d)", head[: head.index("Total debt ")])
            if years[-2:] == [str(doc["fiscal_year"]), str(doc["fiscal_year"] - 1)]:
                for h, v in zip(years[-2:], debt.groups()):
                    facts.append(
                        dict(
                            metric="total debt",
                            label="Total debt",
                            source_label="Total debt",
                            page=n,
                            year=int(h),
                            header=h,
                            raw=v,
                            value=str(number(v)),
                            unit="millions",
                            currency=doc["report_currency"],
                            statement_type="notes",
                            period_type="instant",
                            table_title="Debt note before current portion split",
                            parent=f"debt{n}",
                            row_index=0,
                        )
                    )
                tables[str(n)] = {"text": raw, "parsed": debt[0], "header": years[-2:]}
        if kind not in RULES:
            continue
        rows, parent, rest = borderless(raw, n)
        if not rows:
            issues.append(f"Page {n}: no unambiguous annual header; check manually")
            continue
        info[str(n)]["title"] = rows[0]["caption"]
        tables[str(n)] = {"text": raw, "parsed": parent, "header": list(rows[0]["values"])}
        for line in rest.splitlines():
            if re.search(r"\d[\d,.()]*\s+[$(\s]*\d", line) and not re.fullmatch(r"(?:20\d\d\s*)+", line):
                issues.append(f"Page {n}: review residual {clean(line)[:140]}")
        for i, r in enumerate(rows):
            label = r["label"].split(":")[-1].strip().rstrip("*. ")
            norm = label.lower().replace("’", "'").replace("\ufffd", "'")
            metric = next((key for key, pat in RULES[kind].items() if re.fullmatch(pat, norm)), None)
            if not metric:
                continue
            if metric == "diluted EPS" and (
                "average" in r["label"].lower()
                or "shares used" in r["label"].lower()
                or not any("." in v for v in r["values"].values())
            ):
                continue
            if any(f["page"] == n and f["metric"] == metric for f in facts):
                issues.append(f"Page {n}: repeated {metric} below primary presentation, inspect")
                continue
            if (
                metric == "cash and cash equivalents"
                and sum("cash and cash equivalents" in a["label"].lower() for a in rows) > 1
            ):
                issues.append(f"Page {n}: cash is disaggregated")
                continue
            currency, unit = measure(r["caption"], doc["report_currency"])
            if metric == "diluted EPS":
                unit = "units"
            for h, v in r["values"].items():
                val = number(v)
                if val is None or not currency or not unit:
                    issues.append(f"Page {n}: {metric} {h} missing or ambiguous")
                    continue
                facts.append(
                    dict(
                        metric=metric,
                        label=label,
                        source_label=r["label"],
                        page=n,
                        year=int(h),
                        header=h,
                        raw=v,
                        value=str(val),
                        unit=unit,
                        currency=currency,
                        statement_type=kind,
                        period_type="instant" if kind == "balance" else "annual",
                        table_title=r["caption"],
                        parent=r["parent"],
                        row_index=i,
                    )
                )
    reconcile_assets(doc, tables, facts)
    return dict(document=doc, pages=info, tables=tables, facts=facts, issues=issues)
