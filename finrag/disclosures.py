"""Reviewed layouts of supplementary financial tables, by logical page side."""

import re
from decimal import Decimal

# Each position is for the pinned annual PDF and refers to the year-end column.
TURNOVER = {
    "asian": [265, 343, 379, 408, 428],
    "berger": [246, 300, 398, 388, 383],
    "nerolac": [300, 309, 308, 325, 326],
    "indigo": [156, None, None, None, None],
    "shalimar": [129, 161, 177, 171, 173],
}
HIGHLIGHTS = {"asian": [30, 138, 153, 57, 61], "berger": [80, 96, 189, 161, 146]}
RATES = ["inventory turnover", "receivables turnover", "payables turnover"]


def supplements(key, pages, meta, basis):
    c, year = key.split("-")
    y = int(year) - 2022
    group = basis == "consolidated"

    def entry(metric, i, raw, text, unit="x", section="Analytical ratios note"):
        val = Decimal(raw.replace(",", ""))
        if raw not in text or text not in pages[i]["text"] or not val.is_finite():
            raise ValueError("Invalid supplementary source")
        return dict(
            report=key,
            company=meta["name"],
            year=int(year),
            period=int(year),
            basis=basis,
            section=section,
            page=pages[i]["page"],
            side=pages[i]["side"],
            text=text,
            original=text.splitlines()[0][:150],
            metric=metric,
            raw=raw,
            value=str(val),
            unit=unit,
            currency="INR" if unit == "crore" else None,
            crore=str(val) if unit == "crore" else None,
            url=meta["url"],
            comparative=False,
            restated="restated" in pages[i]["text"].lower(),
        )

    if c == "asian":
        i = [101, 141, 159, 175, 79][y] + int(group)
        t = pages[i]["text"]
        if re.search(r"Gross Margin \(Net Sales - Material Cost\)", t, re.I):
            for metric, term in [
                ("net sales", r"\(Net\s+Sales\)"),
                ("material cost", r"Materials? Cost"),
            ]:
                m = re.search(term + r"\s+([\d,]+\.\d+)\s+[\d,]+\.\d+", t, re.I)
                if m:
                    yield entry(metric, i, m[1], m[0], "crore", "Ten-year review")
    if c == "indigo":
        i = ([45, 53, 57, 55, 61] if group else [45, 53, 56, 55, 60])[y]
        matches = list(
            re.finditer(
                r"Gross margin \(%\)((?:\s+\d+\.\d+%?){4,5})", pages[i]["text"], re.I
            )
        )
        if matches:
            m = matches[-1 if group else 0]
            yield entry(
                "reported gross margin",
                i,
                m[1].split()[-1].rstrip("%"),
                m[0],
                "%",
                "Financial highlights",
            )
    if group and c in HIGHLIGHTS:
        i = HIGHLIGHTS[c][y]
        text = pages[i]["text"]
        m = re.search(
            r"Inventory turnover[^\d]{0,80}(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)",
            text,
            re.I,
        )
        if m and re.search("standalone.*consolidated", text[: m.start()], re.I | re.S):
            yield entry(
                "reported inventory turnover",
                i,
                m[3],
                m[0],
                section="Key financial ratios · third column",
            )
    if c == "sirca" and not group:
        # Sirca labels some numerators as COGS OR sales. Preserve its rates without
        # treating the disclosed numerator as verified cost of goods sold.
        i = [121, 144, 142, 147, 211][y]
        t = pages[i]["text"]
        offset = t.lower().index("inventory turnover")
        for metric, rx in zip(
            RATES, [r"inventory turnover", r"trade receivables", r"trade payables"]
        ):
            match = re.search(
                rx + r".{0,180}?(?<![\d,.])(\d+\.\d{2})(?=\s|$)",
                t[offset:],
                re.I | re.S,
            )
            if not match:
                break
            yield entry(
                "reported " + metric,
                i,
                match[1],
                match[0],
                section="Analytical ratios note · issuer convention",
            )
            offset += match.end()
    if c not in TURNOVER or (group and key != "shalimar-2022"):
        return
    i = 177 if group else TURNOVER[c][y]
    if i is None:
        return
    lines = pages[i]["text"].splitlines()
    # All these tables give current, prior and variance, in that order.
    for metric, rx in zip(
        RATES,
        [
            r"Inventory (?:Turnover (?:ratio )?(?:times )?)?Cost of goods",
            r"Trade Receivables?\b",
            r"Trade Payables?\b",
        ],
    ):
        if key == "shalimar-2023" and metric == "payables turnover":
            i = 162
            lines = pages[i]["text"].splitlines()
        for j, line in enumerate(lines):
            if metric == "payables turnover" and not re.search(
                "purchase|cost of goods|turnover|times", line, re.I
            ):
                continue
            if not re.match(r"^(?:\d+ )?" + rx, line, re.I):
                continue
            for n in range(j, min(j + 5, len(lines))):
                if n > j and re.match(r"^(?:\d+ )?(Trade|Net Capital)", lines[n], re.I):
                    break
                m = re.search(r"(?<!\S)(\d+\.\d+)\s+\d+\.\d+(?=\s|$)", lines[n])
                if m:
                    yield entry(
                        "reported " + metric, i, m[1], "\n".join(lines[j : n + 1])
                    )
                    break
            break


# The approved layout and the digest bind these selectors to one exact text.
# No amount is stored here or written to the ledger.
_EBITDA_TEXT = {
    "akzo-2024": "8cf7cd30018163fa084643e106b98388c64fb4bc0e640aa3a2c2ace084e9e4b6",
    "akzo-2025": "3be5264ade771802796ba62b973ca4464ed07d9471252eac4ca0bd05b1369c06",
    "akzo-2026": "bb0f2cafd4498b955046d0551a9ba60a78f67f66b2ecc36903afbc6667e99df1",
    "asian-2024": "ad533f4448d2b436b4fd520b7466844dc2c4dde740af58fe7ba1053d47b92da4",
    "asian-2025": "777c1588698b5b0ce739d8dbdbf234b9a5e0ffd745fb855f790be24ca8f5cfc3",
    "asian-2026": "620c5a76effc74217db410772a840f72d899ca93868a0d9a4c666435587ce8f9",
    "berger-2024": "c33264862ca9c523aeb92db80750732c0c9d99146214902f98e637220a1c0a86",
    "berger-2025": "10262bdc0ca35fa0b24d74eec53e482589f06f862e89760aa690063fd5ac4586",
    "berger-2026": "de2b2cb49c71f5fb6256aeea957f38242714bee2ed06d13a3c02201ddf943cac",
    "indigo-2024": "1eaa60d31d0e39b440e9534e8790aabc524b6992aeea732cca7d328997cbcca2",
    "indigo-2025": "62203392ff2bc7a83bd279c0b1e13cd0c4beaf3a6693d0500bd4e5746c2d9918",
    "indigo-2026": "e669bd52c6979830b4b4bc74efcd5b7abd831fdf475fcfc02e7855025221a76e",
    "nerolac-2024": "ce4c766461314e8a3aeb956e674f2c3f0492c397319e4905bce72316c0936425",
    "nerolac-2025": "2865a10087e3ece7644cdb6c7b73d446a0481791586e9e391dc05f17c92ee0f8",
    "nerolac-2026": "cefd245585dc966ed21c49a36fa236603d3391088e5481f4733aa761aacadf27",
    "shalimar-2024": "75e548c9be52f442bc93da24e5a87a0df5c1f406fc4a454b38d9e1543d91cd1f",
    "shalimar-2025": "3885d4ab6912db0d63dcb332509048b00ba5c078dc29297696c5d5352793fab2",
    "shalimar-2026": "5236a173b810365de13c7669873583e70ae1d687b08b31deac5e97c615140e9d"
}
_REVIEW_PAGES = {
    "akzo": [(18, 0), (20, 0), (13, 0)],
    "indigo": [(37, 0), (60, 0), (39, 0)],
    "nerolac": [(139, 0), (152, 0), (150, 0)],
    "shalimar": [(36, 0), (32, 0), (36, 0)],
    "asian": [((323, 0), (416, 0)), ((177, 1), (223, 0)), ((184, 1), (233, 0))],
    "berger": [((201, 1), (253, 0)), ((198, 0), (255, 0)), ((195, 1), (254, 0))],
}


def reported_ebitda(key, basis, meta, lookup, operating=False, *, comparative=False):
    """Read a reviewed issuer table at query time. Never derive adjusted earnings."""
    issuer, year = key.split("-")
    if (key not in _EBITDA_TEXT or meta["text_hash"] != _EBITDA_TEXT[key]
            or meta["issuer"] != issuer or meta["year"] != int(year)
            or basis not in ("standalone", "consolidated")):
        raise StopIteration("unreviewed source")
    group = basis == "consolidated"
    if operating and not (issuer == "akzo" or issuer == "berger" and not group):
        raise StopIteration("no explicit operating label")
    if issuer == "nerolac" and group or issuer == "shalimar" and year == "2026":
        raise StopIteration("unverified definition")
    loc = _REVIEW_PAGES[issuer][int(year) - 2024]
    if issuer in ("asian", "berger"):
        loc = loc[int(group)]
    text = lookup.get(loc, "")
    label, unit, col, count = "EBITDA", "crore", 0, 2
    if issuer in ("akzo", "indigo"):
        if "Standalone Consolidated" not in text:
            raise StopIteration("missing column headers")
        col, count = (2 if group else 0), 4
        if issuer == "akzo":
            label = r"Operating Profit \(EBITDA\)\*?"
            unit = "crore" if year == "2026" else "million"
            definition = "Board operating profit before depreciation, other income net of finance costs and exceptional items."
        else:
            unit = "lakh"
            definition = "Board revenue from operations less the expenses shown above EBITDA, before other income."
    elif issuer == "asian":
        label = "EARNING BEFORE INTEREST, TAX, DEPRECIATION AND AMORTISATION"
        definition = "Statement subtotal I minus II, including other income and before any associate share and exceptional items."
    elif issuer == "berger":
        label = "EBITDA" if group else "Operating Profit - EBITDA"
        definition = "Five-year summary subtotal before depreciation, finance costs, exceptional items and any joint venture share."
    elif issuer == "nerolac":
        label = r"Profit Before Depreciation, Interest, Exceptional Item,? and Tax(?: \(PBDIT\))?"
        definition = "Standalone PBDIT before other income and exceptional items, as shown in the board summary."
    else:
        label = r"Profit/\(Loss\) before Depreciation, Finance Costs,"
        col, count = (2 if group else 0), 4
        definition = "Directors’ summary before depreciation, finance costs, exceptional items and tax."
    amount = r"\(?[\d,]+(?:\.\d+)?\)?"
    hits = list(re.finditer(label + (r"\s+(" + amount + ")") * count, text, re.I))
    if len(hits) != 1 or unit not in text.lower():
        raise StopIteration("unconfirmed issuer table")
    hit = hits[0]
    if comparative:
        if int(year) <= 2024:
            raise StopIteration("Excluded comparative")
        col += 1
    raw = hit[col + 1]
    value = Decimal(raw.strip("()").replace(",", "")) * (-1 if raw.startswith("(") else 1)
    crore = value / {"lakh": 100, "million": 10, "crore": 1}[unit]
    # Transient citation, including the actual current-year column, never a calculation input.
    citation = dict(report=key, company=meta["name"], year=int(year), period=int(year) - int(comparative),
                    basis=basis, page=loc[0], side=loc[1], text=hit[0], raw=raw,
                    column=col + 1, value=str(value), currency="INR", unit=unit,
                    section=definition, url=meta["url"], metric="issuer-reported EBITDA")
    return dict(metric="operating EBITDA" if operating else "issuer-reported EBITDA",
                report=key, basis=basis, formula=None, definition=definition,
                value=str(crore), unit="INR crore", inputs=[citation])


def exceptional_line(key, basis, meta, pages, metric):
    """Cite only the audited consolidated statement reviewed in Phase 5C."""
    if (key != "shalimar-2026" or basis != "consolidated"
            or meta["text_hash"] != _EBITDA_TEXT[key]):
        raise StopIteration("No reviewed statement line for this filing and basis.")
    page = pages.get((190, 0), "")
    pattern = (r"(?:Loss ){5}(?:before ){5}(?:exceptional ){5}(?:items ){5}(?:and ){5}(?:tax ){5}(\([\d,.]+\))"
               if metric == "loss before exceptional items"
               else r"Exceptional items 41 b&c ([\d,.]+) -")
    hits = list(re.finditer("^" + pattern, page, re.M))
    if len(hits) != 1 or "Rupees crore" not in page:
        raise StopIteration("Audited statement line unavailable.")
    raw = hits[0][1]
    value = Decimal(raw.strip("()").replace(",", "")) * (-1 if raw.startswith("(") else 1)
    citation = dict(report=key, basis=basis, metric=metric, company=meta["name"], year=2026,
                    period=2026, section="Audited consolidated statement of profit and loss",
                    page=190, side=0, column=1, raw=raw, value=str(value), unit="crore",
                    currency="INR", url=meta["url"], text=hits[0][0])
    return dict(report=key, basis=basis, metric=metric, inputs=[citation], formula=None,
                unit="INR crore", value=str(value))
