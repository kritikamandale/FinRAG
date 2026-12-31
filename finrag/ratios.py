"""Calculations use current and comparative columns from one annual filing."""

import re
from decimal import Decimal

from .ledger import SCALE

FORMULAS = {
    "revenue growth": "100 × (revenue / comparative revenue − 1)",
    "net profit margin": "100 × PAT / revenue",
    "EBIT": "PBT + finance costs",
    "EBITDA": "PBT + finance costs + depreciation and amortisation",
    "EBIT margin": "100 × EBIT / revenue",
    "EBITDA margin": "100 × EBITDA / revenue",
    "gross margin": "100 × (revenue − disclosed COGS) / revenue",
    "current ratio": "current assets / current liabilities",
    "quick ratio": "(current assets − inventory) / current liabilities",
    "debt to equity": "(current + non-current borrowings) / equity",
    "ROE": "100 × PAT / average equity",
    "ROCE": "100 × EBIT / average (total assets − current liabilities)",
    "working capital": "current assets − current liabilities",
    "inventory turnover": "reported cost of goods sold / average inventory",
    "receivables turnover": "revenue / average current trade receivables",
    "payables turnover": "total purchases / average trade payables",
    "cash conversion cycle": "365 × (1 / inventory turnover + 1 / receivables turnover − 1 / payables turnover)",
    "free cash flow": "operating cash flow − absolute cash purchases of fixed assets per cited line",
    "payables": "micro dues + other dues",
    "operating expenses": "total expenses less finance costs and D&A when included",
}


def ten_year_comparative(row):
    """The prior-year column printed beside Asian Paints' ten-year review figures."""
    columns = re.search(r"([\d,]+\.\d+)\s+([\d,]+\.\d+)\s*$", row["text"])
    if not columns or columns[1] != row["raw"] or row["unit"] != "crore":
        raise StopIteration(row["metric"])
    value = columns[2].replace(",", "")
    return dict(row, raw=columns[2], value=value, crore=value, period=row["year"] - 1, comparative=True)


def calculate(rows, key, basis, metric, prior=False):
    """Calculate one metric. With prior, use the previous-year column of the same filing."""
    year = int(key[-4:])
    inputs = []
    if prior:
        rows = rows + [
            ten_year_comparative(r)
            for r in rows
            if r["metric"] in ("net sales", "material cost") and r["period"] == r["year"]
        ]

    def get(m, n=0):
        n += int(prior)
        matches = [
            r
            for r in rows
            if r["report"] == key
            and r["period"] == year - n
            and r["basis"] == basis
            and r["metric"] == m
        ]
        if not matches:
            raise StopIteration(m)
        if len({(r["value"], r["unit"], r["currency"]) for r in matches}) > 1:
            raise ValueError(f"Conflicting duplicate records for {key} {basis} {m}")
        r = matches[0]
        if r["year"] != year or r["currency"] != "INR" or r["unit"] not in SCALE:
            raise ValueError("Invalid context")
        v = Decimal(r["value"]) * SCALE[r["unit"]]
        if not v.is_finite() or v != Decimal(r["crore"]):
            raise ValueError("Invalid amount")
        if r not in inputs:
            inputs.append(r)
        return v

    def pay(n):
        return get("micro dues", n) + get("other dues", n)

    def avg(m):
        return (get(m) + get(m, 1)) / 2

    def ebit():
        return get("PBT") + get("finance costs")

    def ebitda():
        return ebit() + get("depreciation")

    def inv():
        return get("COGS") / avg("inventory")

    def rec():
        return get("revenue") / avg("receivables")

    def payable():
        return get("total purchases") / ((pay(0) + pay(1)) / 2)

    def rev_growth():
        current = get("revenue")
        prior = get("revenue", 1)
        if prior <= 0:
            raise ArithmeticError("Non-positive comparative revenue")
        return 100 * (current / prior - 1)

    def debt_equity():
        eq = get("equity")
        if eq <= 0:
            raise ArithmeticError("Non-positive equity")
        return (get("current borrowings") + get("non-current borrowings")) / eq

    functions = {
        "revenue growth": rev_growth,
        "net profit margin": lambda: 100 * get("PAT") / get("revenue"),
        "EBIT": ebit,
        "EBITDA": ebitda,
        "EBIT margin": lambda: 100 * ebit() / get("revenue"),
        "EBITDA margin": lambda: 100 * ebitda() / get("revenue"),
        "gross margin": lambda: 100 * (get("revenue") - get("COGS")) / get("revenue"),
        "current ratio": lambda: get("current assets") / get("current liabilities"),
        "quick ratio": lambda: (
            (get("current assets") - get("inventory")) / get("current liabilities")
        ),
        "debt to equity": debt_equity,
        "ROE": lambda: 100 * get("PAT") / avg("equity"),
        "ROCE": lambda: (
            100 * ebit() / (avg("total assets") - avg("current liabilities"))
        ),
        "working capital": lambda: get("current assets") - get("current liabilities"),
        "inventory turnover": inv,
        "receivables turnover": rec,
        "payables turnover": payable,
        "cash conversion cycle": lambda: 365 * (1 / inv() + 1 / rec() - 1 / payable()),
        "free cash flow": lambda: get("operating cash flow") - abs(get("capex")),
        "payables": lambda: pay(0),
        "operating expenses": lambda: (
            get("total expenses")
            if key.startswith("asian-")
            else get("total expenses") - get("finance costs") - get("depreciation")
        ),
    }
    formula = FORMULAS.get(metric)

    def rate(name):
        if prior:  # Issuer rates are recorded for the current year only.
            raise StopIteration(name)
        record = next(
            r
            for r in rows
            if r["metric"] == "reported " + name
            and r["basis"] == basis
            and r["report"] == key
            and r["year"] == r["period"] == year
        )
        unit = "%" if name == "gross margin" else "x"
        if record["unit"] != unit or record["currency"] is not None:
            raise ValueError("Invalid ratio unit")
        inputs.append(record)
        return Decimal(record["value"])

    if metric == "gross margin" and key.startswith("asian-"):
        sales = get("net sales")
        value = 100 * (sales - get("material cost")) / sales
        formula = "100 × (net sales − material cost) / net sales, using the rounded ten-year review"
    elif metric in (
        "gross margin",
        "inventory turnover",
        "payables turnover",
        "cash conversion cycle",
    ):
        try:
            value = functions[metric]()
        except StopIteration:
            inputs.clear()
            if metric == "cash conversion cycle":
                value = 365 * (
                    1 / rate("inventory turnover")
                    + 1 / rate("receivables turnover")
                    - 1 / rate("payables turnover")
                )
                formula += " using issuer-reported turnover rates"
            else:
                value = rate(metric)
                formula = None
    else:
        value = functions[metric]() if metric in functions else get(metric)
    unit = (
        "%"
        if metric.endswith("margin") or metric in ("ROE", "ROCE", "revenue growth")
        else "days"
        if metric == "cash conversion cycle"
        else "x"
        if metric.endswith(("ratio", "turnover", "to equity"))
        else "INR crore"
    )
    return dict(
        metric=metric,
        value=str(value),
        unit=unit,
        formula=formula,
        inputs=inputs,
        report=key,
        basis=basis,
    )


def compare(current, previous, op):
    """Percentage, absolute or percentage-point change between the two columns of one filing."""
    report, basis, metric, unit = (current[k] for k in ("report", "basis", "metric", "unit"))
    year = int(report[-4:])
    if any(previous[k] != current[k] for k in ("report", "basis", "metric", "unit")) or previous.get(
        "definition"
    ) != current.get("definition"):
        raise ValueError("Incompatible comparison")
    for shift, side in enumerate((current, previous)):
        if not side["inputs"] or any(
            r["report"] != report or r["basis"] != basis or r["currency"] != "INR" or r["period"] != year - shift
            for r in side["inputs"]
        ):
            raise ValueError("Incompatible comparison inputs")
    if unit != ("%" if op == "points" else "INR crore"):
        raise ValueError("Incompatible comparison unit")
    now, before = Decimal(current["value"]), Decimal(previous["value"])
    if metric == "capex":  # Outflows are negative in the statement. Compare the amounts spent.
        now, before = abs(now), abs(before)
    if op == "growth":
        if before <= 0:
            raise ArithmeticError(f"FY{year - 1} {metric} is zero or negative, so percentage growth has no meaning.")
        value, unit, suffix = 100 * (now / before - 1), "%", " growth"
        formula = f"100 × ({metric} / comparative {metric} − 1)"
    else:
        value, suffix = now - before, " change"
        formula = f"{metric} − comparative {metric}"
        if op == "points":
            unit = "percentage points"
    return dict(
        metric=metric + suffix,
        value=str(value),
        unit=unit,
        formula=formula,
        inputs=current["inputs"] + [r for r in previous["inputs"] if r not in current["inputs"]],
        report=report,
        basis=basis,
    )
