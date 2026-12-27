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
