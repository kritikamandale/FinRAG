"""Annual consolidated figures. Only validated input cells may reach the calculator."""

import re
from decimal import Decimal as D

from langsmith import tracing_context

from .answers import MISSING
from .provider import CELL_PROMPT, generate
from .query import EQUITY, FORMULAS, parse
from .retrievers import StatementRetriever
from .statements import SCALES


def calculate(name, rows):
    formula, suffix, keys = FORMULAS[name]
    if len(rows) != len(keys) or not rows:
        return None
    first = rows[0]
    for row, key in zip(rows, keys):
        if (
            row["metric"] != key.lstrip("-")
            or row["company"] != first["company"]
            or row["year"] != first["year"] - int(key.startswith("-"))
            or not row["currency"]
            or row["currency"] != first["currency"]
            or row["unit"] not in SCALES
            or row["period_type"]
            != (
                "instant"
                if row["metric"] in (EQUITY, "current assets", "current liabilities", "total debt")
                else "annual"
            )
            or row["value"] is None
            or not D(row["value"]).is_finite()
        ):
            return None
    a, b, *rest = [D(r["value"]) * SCALES[r["unit"]] / SCALES[first["unit"]] for r in rows]
    if name == "free cash flow":
        return a - abs(b), first["currency"] + " " + first["unit"], formula
    if name == "return on equity":
        if "noncontrolling" in first["label"].lower() or first["document_id"].split("-")[0] in (
            "tesla",
            "berkshire",
            "coke",
            "walmart",
        ):
            return None
        b = (b + rest[0]) / 2
    if not b:
        return None
    value = ((a - b if name == "revenue growth" else a) / b) * (100 if suffix == "%" else 1)
    return value.quantize(D(".01")), suffix, formula


def choose(question, candidates):
    fields = ("company", "year", "metric", "value", "unit", "currency", "label", "document_id", "page")
    data = {f"F{i}": {k: r[k] for k in fields} for i, r in enumerate(candidates)}
    return generate(CELL_PROMPT, dict(question=question, cells=data), data, "value")


def financial(question, documents, cloud=False, *, plan=None):
    docs = [d["document"] for d in documents]
    plan = plan or parse(question, docs)
    if plan.narrative:
        return None
    result = dict(
        answer=MISSING,
        sources=[],
        values=[],
        unit=None,
        claims=[],
        used=[],
        candidates=[],
        debug=dict(plan=plan, alternatives=[], reason=plan.reason),
    )
    if plan.reason or not plan.metrics or not docs:
        return result
    q = plan.normalized
    terms = plan.metrics
    scope = {d["document_id"].split("-")[0] for d in docs}
    years = list(plan.years)
    metric = terms[0]
    calc = metric in FORMULAS
    multi = len(docs) > 1
    combine = bool(re.search(r"\b(combined|sum of|add together)\b", q))
    diff = bool(re.search(r"\b(higher|larger|difference|gap|greater|more than|by how much|lower)\b", q))
    valid = plan.period not in ("quarter", "YTD")
    if multi and years and set(years) != {d["fiscal_year"] for d in docs}:
        valid = False
    if len(years) > 5 or len(terms) > 5:
        return result
    if len(scope) > 1 and len({d["fiscal_year"] for d in docs}) > 1 and diff:
        valid = False
    if re.search(
        r"\b(basic|adjusted|calendar|parent|forecast|projected|monthly|ttm|international|domestic|attributable|excluding|per employee|per customer|eur|gbp|inr|cad|china|iphone|aws|services|product|advertising|ebitda|dividends?|headcount|cagr|automotive|cloud|europe|north america|half year|h[12])\b",
        q,
    ):
        valid = False
    if len(terms) > 1 and any(t in FORMULAS for t in terms):
        valid = False
    if ("growth" in q or "%" in q or "percentage" in q) and not calc:
        valid = False
    if not valid:
        result["debug"]["reason"] = "The requested scope, period or measure is unsupported."
        return result
    needs = []
    pool = []
    for data, doc in zip(documents, docs):
        pool.extend({**doc, **f} for f in data["facts"])
        periods = [doc["fiscal_year"]] if multi or not years else years
        if (
            not multi
            and not years
            and re.search(r"year over year|yoy|previous year|prior year", q)
            and not calc
        ):
            periods = [doc["fiscal_year"] - 1, doc["fiscal_year"]]
        if metric == "revenue growth" and len(periods) == 2 and periods[1] - periods[0] == 1:
            periods = periods[1:]
        for year in periods:
            for key in FORMULAS[metric][2] if calc else terms:
                needs.append((doc["document_id"], key.lstrip("-"), year - int(key.startswith("-"))))

    if metric == "revenue growth" and multi and len(scope) == 1:
        current, prior = sorted(docs, key=lambda d: d["fiscal_year"], reverse=True)[:2]
        if len(docs) != 2 or current["fiscal_year"] - prior["fiscal_year"] != 1:
            return result
        needs = [(d["document_id"], "revenue", d["fiscal_year"]) for d in (current, prior)]
    if (
        metric == "revenue growth"
        and not multi
        and len(years) > 1
        and (len(years) != 2 or years[1] - years[0] != 1)
    ):
        result["debug"]["reason"] = "Revenue growth requires consecutive fiscal years."
        return result

    if plan.unit and (calc or combine or diff or len(needs) != 1 or metric == "diluted EPS"):
        result["debug"]["reason"] = "Request one reported monetary amount for scale conversion."
        return result
    retriever = StatementRetriever(pool=pool, needs=needs, currency=plan.currency)
    with tracing_context(enabled=False):
        cells = retriever.invoke(question)
    result["debug"].update(needs=needs, alternatives=retriever.decisions)
    if not cells:
        if any(x["reason"] == "conflict" for x in retriever.decisions):
            result["debug"]["reason"] = "Conflicting statement rows. Check the original filing."
            return result
        result["debug"]["reason"] = (
            "Cannot verify every required input, period and unit in the selected reports."
        )
        return result
    candidates = [d.metadata for d in cells]
    tables = {d["document"]["document_id"]: d.get("tables", {}) for d in documents}
    for cell in candidates:
        table = tables[cell["document_id"]].get(str(cell["page"]))
        if not table or cell["header"] not in table["header"] or cell["raw"] not in table["text"]:
            result["debug"]["reason"] = "The original statement page does not verify the cell."
            return result
    result["candidates"] = candidates
    by_key = {(r["document_id"], r["metric"], r["year"]): r for r in candidates}
    required = [by_key[n] for n in needs]
    if len({r["currency"] for r in required}) > 1:
        result["debug"]["reason"] = "Currencies differ. No currency conversion was applied."
        return result
    if multi and metric == "diluted EPS" and len({r["year"] for r in required}) > 1:
        return result

    def source(cell):
        r = cell.metadata
        return dict(
            report="berkshire" if r["document_id"] == "berkshire-2024" else r["document_id"],
            page=r["page"],
            kind="row",
            cited=False,
            company=r["company"],
            year=r["fiscal_year"],
            section=r["statement_type"],
            record_id=cell.id,
            fiscal_period=r["year"],
            source_url=r.get("source_url"),
            label=r["source_label"],
            raw=r["raw"],
            currency=r["currency"],
            unit=r["unit"],
            document=r["source_document"],
            text=cell.page_content,
        )

    result["sources"] = list(map(source, cells))
    if (combine or diff) and (
        calc
        or len(terms) != 1
        or len({(r["currency"], r["unit"]) for r in required}) != 1
        or len(required) < 2
        or (diff and len(required) != 2)
        or (
            combine
            and (
                len(scope) != len(required)
                or len({r["year"] for r in required}) > 1
                or metric == "diluted EPS"
            )
        )
    ):
        return result
    substitutions = []
    lines = []
    values = []
    size = len(FORMULAS[metric][2]) if calc else 1
    for i in range(0, len(required), size):
        rows = required[i : i + size]
        a = rows[0]
        if calc:
            outcome = calculate(metric, rows)
            if outcome is None:
                return result
            amount, unit, formula = outcome
            lines.append(f"{a['company']} FY{a['year']} · {metric} = {amount:,} {unit} ({formula})")
            operands = [str(D(r["value"]) * SCALES[r["unit"]] / SCALES[a["unit"]]) for r in rows]
            expression = formula
            for label, value in zip(FORMULAS[metric][2], operands):
                if metric == "return on equity":
                    expression = f"{operands[0]} / (({operands[1]} + {operands[2]}) / 2) × 100"
                    break
                if metric == "revenue growth":
                    expression = f"({operands[0]} − {operands[1]}) / {operands[1]} × 100"
                    break
                expression = expression.replace("closing " + label, label).replace(label, value)
            substitutions.append(f"Inputs in {a['currency']} {a['unit']} · {expression}")
            values.append(str(amount))
        for r in rows:
            display = f"{r['currency']} {r['unit']}"
            lines.append(
                f"{r['company']} FY{r['year']} · {r['metric']} ({r['label']}) = {D(r['value']):,} {display} [{r['document_id']} p. {r['page']}]"
            )
            if not calc:
                values.append(r["value"])
                unit = display
    if combine or diff:
        nums = list(map(D, values))
        amount = sum(nums) if combine else abs(nums[0] - nums[1])
        title = "Combined sum" if combine else "Absolute difference"
        if diff and amount:
            winner = required[nums.index(max(nums))]
            title += f" ({winner['company']} FY{winner['year']} higher)"
        expression = " + ".join(f"({n})" for n in nums) if combine else f"|{nums[0]} − ({nums[1]})|"
        lines.insert(0, f"{title} = {amount:,} {unit}")
        substitutions.append(f"Inputs in {unit} · {expression}")
        values = [str(amount)]
    if plan.unit and required[0]["unit"] != plan.unit:
        cell = required[0]
        scale = D(SCALES[cell["unit"]]) / SCALES[plan.unit]
        amount = D(cell["value"]) * scale
        factor = f"/ {1 / scale:.0f}" if scale < 1 else f"× {scale:.0f}"
        unit = cell["currency"] + " " + plan.unit
        lines.insert(0, f"Calculated · {metric} ({cell['value']} {factor}) = {amount:,} {unit}")
        values = [str(amount)]
    if cloud and candidates:
        claims = choose(question, candidates)
        result["claims"] = claims
        expected = {f"F{candidates.index(r)}": r["value"] for r in required}
        if (
            not isinstance(claims, list)
            or len(claims) != len(expected)
            or any(not isinstance(c, dict) or not isinstance(c.get("id"), str) for c in claims)
            or {c["id"]: c.get("value") for c in claims} != expected
        ):
            return result
    for r in required:
        result["sources"][candidates.index(r)]["cited"] = True
    result.update(substitutions=substitutions, answer="\n".join(lines), values=values, unit=unit, used=required)
    return result
