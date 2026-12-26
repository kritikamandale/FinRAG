"""Deterministic request interpretation, independent of source selection and generation."""

import re
from dataclasses import dataclass

from .answers import YEAR
from .statements import METRICS, RULES, measure, period_type

EQUITY = "shareholders' equity"
# Inputs are relative to the requested fiscal year.
FORMULAS = {
    "revenue growth": ("((revenue − prior revenue) / prior revenue) × 100", "%", ["revenue", "-revenue"]),
    "net profit margin": ("net income / revenue × 100", "%", ["net income", "revenue"]),
    "gross profit margin": ("gross profit / revenue × 100", "%", ["gross profit", "revenue"]),
    "operating margin": ("operating income / revenue × 100", "%", ["operating income", "revenue"]),
    "current ratio": ("current assets / current liabilities", "×", ["current assets", "current liabilities"]),
    "debt to equity": ("total debt / closing shareholders' equity", "×", ["total debt", EQUITY]),
    "return on equity": (
        "net income / average opening and closing shareholders' equity × 100",
        "%",
        ["net income", EQUITY, "-" + EQUITY],
    ),
    "free cash flow": (
        "operating cash flow − |capital expenditure|",
        "",
        ["operating cash flow", "capital expenditure"],
    ),
}
ALIASES = {
    "sales": "revenue",
    "revenues": "revenue",
    "net sales": "revenue",
    "net earnings": "net income",
    "net profit": "net income",
    "eps": "diluted EPS",
    "earnings per share": "diluted EPS",
    "cash from operations": "operating cash flow",
    "cash flow from operations": "operating cash flow",
    "capex": "capital expenditure",
    "capital expenditures": "capital expenditure",
    "cost of sales": "cost of revenue",
    "stockholders' equity": EQUITY,
    "stockholders equity": EQUITY,
    "shareholders equity": EQUITY,
    "gross margin": "gross profit margin",
    "net margin": "net profit margin",
    "operating profit margin": "operating margin",
    "roe": "return on equity",
    "fcf": "free cash flow",
    "growth in revenue": "revenue growth",
    "d/e": "debt to equity",
}
ALIASES.update(
    {
        "operating cash flows": "operating cash flow",
        "cash flows from operating activities": "operating cash flow",
        "cash from operating activities": "operating cash flow",
        "net cash provided by operating activities": "operating cash flow",
        "cash flows from investing activities": "investing cash flow",
        "cash flows from financing activities": "financing cash flow",
        "net income margin": "net profit margin",
        "sales growth": "revenue growth",
        "operating profit": "operating income",
    }
)
for term in METRICS + list(FORMULAS):
    ALIASES[term.lower()] = term
NAMES = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(ALIASES, key=len, reverse=True))) + r")\b")
COMPANIES = {
    "coca cola": "coke",
    "google": "alphabet",
    "berkshire hathaway": "berkshire",
    "meta platforms": "meta",
    **{
        c: c
        for c in "apple amazon alphabet meta berkshire nvidia tesla coke costco walmart microsoft jpmorgan reliance infosys tcs".split()
    },
}


COMPANIES.update(
    {
        "aapl": "apple",
        "amzn": "amazon",
        "nvda": "nvidia",
        "goog": "alphabet",
        "googl": "alphabet",
        "brk.b": "berkshire",
        "brk.a": "berkshire",
        "tsla": "tesla",
        "wmt": "walmart",
        "ko": "coke",
        "msft": "microsoft",
        "costco wholesale": "costco",
        "facebook": "meta",
    }
)
CATEGORIES = {metric: kind for kind, rules in RULES.items() for metric in rules}
NARRATIVE = re.compile(
    r"\b(why|explains?|drivers?|factors?|affected|attributed|contributed|reasons?|drove|caused|influenced|segments?|notes?|footnotes?|policies|accounting|risks?|impact|causes?|discussion|breakdown|how did .* affect|sales of|insurance and other|standalone|parent company|unconsolidated|strategy|outlook|md&a|management discussion|competition|competitive|challenges?)\b"
)


@dataclass(frozen=True)
class Query:
    original: str
    normalized: str
    companies: tuple[str, ...]
    metrics: tuple[str, ...]
    years: tuple[int, ...]
    statements: tuple[str, ...]
    period: str
    currency: str | None
    unit: str | None
    kind: str
    reason: str = ""

    @property
    def narrative(self):
        return self.kind in ("narrative", "explanation")


def parse(question, documents=()):
    q = question.lower().replace("-", " ").replace("\u2019", "'")
    q = re.sub(r"\bfy\s*['\u2018]?(\d{2})\b", r"fy20\1", q)
    q = re.sub(r"\btop line\b", "revenue", q)
    q = re.sub(r"\bocf\b", "operating cash flow", q)
    q = re.sub(r"\bopex\b", "operating expenses", q)
    if "cash flow" in q or re.search(r"\bcash (used|provided|generated)", q):
        q = re.sub(r"\b(operating|investing|financing) activities\b", r"\1 cash flow", q)
    metrics = tuple(dict.fromkeys(ALIASES[m[0]] for m in NAMES.finditer(q)))
    years = tuple(sorted(set(map(int, YEAR.findall(q)))))
    names = {v for k, v in COMPANIES.items() if re.search(r"\b" + re.escape(k) + r"\b", q)}
    if re.search(r"\bCOST\b", question) and not re.search(r"cost of", q):
        names.add("costco")
    companies = tuple(sorted(names))
    selected = {d["document_id"].split("-")[0] for d in documents}
    currency, unit = measure(question)
    money = set(re.findall(r"\b(?:usd|eur|inr|gbp|cad|aud|jpy|cny|chf)\b", q))
    if money and not currency:
        currency = next(iter(money)).upper()
    if re.search(r"\bus dollars?\b", q):
        currency = "USD"
    period = period_type(q)
    explicit = tuple(
        k
        for k, pat in (
            ("income", "income statement"),
            ("balance", "balance sheet"),
            ("cash flow", "cash flow statement"),
        )
        if pat in q
    )
    inputs = [k.lstrip("-") for m in metrics for k in (FORMULAS[m][2] if m in FORMULAS else [m])]
    inferred = tuple(dict.fromkeys(CATEGORIES[k] for k in inputs))
    sections = explicit or inferred
    reason = ""
    narrative = bool(NARRATIVE.search(q) or re.search(
        r"\b(what (raised|lowered|prompted|led to|explains)|expect\w*|anticipate\w*|outlook|trend in|penetration)\b", q
    ))
    unknown_owner = re.search(
        r"\b([A-Za-z][\w.]+)['’]s\s+(?:FY\s*\d+\s+)?(?:total |net |gross |operating |annual |current )?(?:revenue|sales|income|assets|margin|profit|liabilities|cash|earnings|debt)\b",
        question,
        re.I,
    )
    if (
        documents
        and unknown_owner
        and not names
        and unknown_owner[1].lower()
        not in ("company", "issuer", "firm", "group", "business", "report", "year")
    ):
        reason = "Confirm the issuer and choose its report."
    elif documents and names and selected != names:
        reason = "Select reports for the companies named in the question."
    elif len(money) > 1:
        reason = "Specify one currency. Currency conversion is unavailable."
    elif (
        not narrative
        and not metrics
        and re.search(
            r"\b(profit|margin|earnings|income|cash flow|debt|ratio|sales growth rate|ebitda|ebit|dividends?|market cap|headcount)\b",
            q,
        )
    ):
        reason = "Specify a supported metric such as net income or operating margin."
    elif not narrative and metrics and explicit and not set(inferred) <= set(explicit):
        reason = "The requested statement does not contain all required inputs."
    elif not narrative and metrics and re.search(r"\b(last|this|next) (fiscal )?year\b", q) and not years:
        reason = "Specify an exact fiscal year."
    elif (
        not narrative
        and metrics
        and re.search(r"\b(compare|versus|vs)\b", q)
        and len(metrics) == 1
        and len(documents) < 2
        and len(names) < 2
        and len(years) < 2
        and not re.search(r"prior|previous|yoy|year over year", q)
    ):
        reason = "Specify the comparison periods or select another report."
    if not reason and re.search(r"\bper\b|/|\bdivided by\b", re.sub(
        r"\b(?:earnings per share|d/e|per the (?:report|filing))\b", "", q
    )):
        reason = "Unsupported denominator. Specify a supported ratio or ask for a reported total."
    if not reason and re.search(r"\b(exact (?:day|date|price)|last ever|will .* (?:ever|close at))\b", q):
        reason = "An exact prediction cannot be verified from an annual filing."
    if not reason and not metrics and not narrative and re.search(
        r"\b(how much .* (?:make|earn)|(?:the |what )?change (?:for|at|in)|how (?:did|is) .{1,45} doing)\b", q
    ):
        reason = "Specify a financial metric and the comparison periods."
    if reason:
        kind = "unavailable"
    elif narrative or not metrics:
        kind = "explanation" if metrics else "narrative"
    elif any(m in FORMULAS for m in metrics):
        kind = "calculation"
    elif re.search(r"\b(combined|difference|higher|sum of|gap|by how much)\b", q) and len(documents) > 1:
        kind = "multi_document"
    elif len(names or selected) > 1:
        kind = "cross_company"
    elif len(years) > 1 or len(documents) > 1 or re.search(r"year over year|yoy|prior year|previous year", q):
        kind = "year_comparison"
    else:
        kind = "fact"
    return Query(question, q, companies, metrics, years, sections, period, currency, unit, kind, reason)
