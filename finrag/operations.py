"""Closed grammar for what a numeric question asks for. No arithmetic and no data access.

Every word is a known token or it is reported as unknown, and an unknown word makes the
caller abstain. Each metric then gets exactly one operation:

  level   the amount or ratio itself
  growth  percentage change on the previous year
  change  absolute change on the previous year
  points  percentage-point change of a margin

A question that names a movement without saying which kind is never answered with a level.
"""

import re
from dataclasses import dataclass, field, replace

LEVEL, GROWTH, CHANGE, POINTS = "level", "growth", "change", "points"
# Wording that needs the fiscal years before it can be resolved, or a question back.
MOVE, PERCENT, DIRECTION = "move", "percent", "direction"
SUFFIX = {GROWTH: " growth", CHANGE: " change", POINTS: " change"}
MARGINS = {"net profit margin", "gross margin", "EBIT margin", "EBITDA margin"}
RATIOS = MARGINS | {
    "ROE", "ROCE", "current ratio", "quick ratio", "debt to equity", "inventory turnover",
    "receivables turnover", "payables turnover", "cash conversion cycle",
}  # fmt: skip
ISSUER = {"issuer-reported EBITDA", "operating EBITDA"}

ASK_OPERATION = "Say whether you want percentage growth or the absolute change in crore."
ASK_EACH = "Say what you need for each metric, for example revenue growth and EBITDA amount."
ASK_RELATION = "Name each metric and its calculation separately. Ratios between metrics are not inferred."
ASK_UNIT = "Choose one monetary unit per metric: crore, lakh, million, billion or thousand."
ASK_PAIR = (
    "Changes are calculated between two consecutive fiscal years of one filing. "
    "Name a consecutive pair, or ask for yearly growth over the period."
)
PERCENT_UNIT = "Growth is a percentage, not a monetary amount. Ask for percentage growth or the absolute change in crore."
MARGIN_POINTS = "A margin is already a percentage. Ask for its change in percentage points."
RATIO_CHANGE = "Growth is not calculated for this ratio. Name two fiscal years to see both values and the change."
CONTRADICTION = "The question excludes the measure or unit it asks for. Rephrase it with what you want to see."
DEFINITION = (
    "No verified adjustment schedule supports that definition. Ask for EBITDA, issuer-reported EBITDA or operating EBITDA."
)
PERIODS = "Ask about one fiscal period at a time when each measure has its own year."
DEFINITIONS = "Name each EBITDA definition with its own measure, for example EBITDA growth and issuer-reported EBITDA growth."
ORDER = "Write the earlier fiscal year first, for example FY2024 to FY2025."
SPAN = "That fiscal-year span is not recognised. Use a form such as FY2025, FY2024-25 or FY2023 to FY2026."

SCALES = dict(crore="crores?|cr", lakh="lakhs?|lacs?", million="millions?|mn", billion="billions?|bn", thousand="thousands?")
_MOVES = (
    "chang(?:e|es|ed|ing)|movements?|mov(?:e|es|ed|ing)|shift(?:s|ed|ing)?|variations?|var(?:y|ies|ied)|variances?"
    "|differences?|different|differ(?:s|ed)?|deltas?|increas(?:e|es|ed|ing)|decreas(?:e|es|ed|ing)|drop(?:s|ped)?"
    "|declin(?:e|es|ed|ing)|falls?|fell|fallen|falling|ris(?:e|es|en|ing)|rose|gain(?:s|ed)?"
    "|contract(?:s|ed|ions?)?|expand(?:s|ed)?|expansions?|fluctuat(?:e|ed|ions?)|swings?|swung|reduc(?:e|ed|tions?)|shr(?:inks?|ank|unk|inking)"
)
FILLERS = set(
    """a about achieved after all also am among an annual any are as asked at be been before best better both calculate
    calculated can check combined companies company compare compared comparing comparison consolidated could current data
    delivered did display do does during each end ended ending exact exactly express expressed fetch find fiscal financial
    five for four fy get give given had has have highest how i if india indian industry instead is issued it its just
    keep keeping largest last latest leave leaving let limited list lowest ltd many me measure metric metrics much my need
    normalise normalize now off on one only or our output over overall own paint paints past per perform performance
    performed period periods please post posted previous prior provide put quantify rate raw recent record recorded
    register registered relate remain report reported reporting reports respective respectively result results return s
    same see selected separate separately seven show shown smallest statement statements strongest t tell term terms than
    that the their them these they this those three time to too total trend trends two up-to us use using want was we were
    what when where whether which will with within would year yearly years you""".split()
) - {"on", "over", "per", "to", "with", "off", "before", "after"}

_TOKENS = [
    ("YEAR", r"(?:19|20)\d\d(?!\d)"),
    ("NUM", r"\d[\d.,]*"),
    ("NEG", r"(?:rather|other) than|instead of|do(?:es)? not|don'?t|not|no|without|exclud(?:e|es|ing)|except|ignoring"),
    ("PP", r"percent(?:age)?[- ]?points?|per cent points?|pps?|ppts?"),
    ("BPS", r"basis[- ]points?|bps?|b\.p\.?"),
    ("CROSS", r"relative to|as an? (?:percent(?:age)?|per cent|share|proportion|fraction|multiple) of"
              r"|(?:ratio|share|proportion) of|divided by|multiplied by|minus|less|times"),
    ("SEP", r"as well as|along with|together with|compared? (?:to|with)|and|but|while|whereas|then|also|plus|with"),
    ("PCT", r"per ?cent(?:ages?)?|percentages?|pct|relative|proportional(?:ly)?"),
    ("YOY", r"yoy|y-o-y|year[- ](?:on|over)[- ]year"),
    ("GROWTH", r"growth"),
    ("GROW", r"grew|grows?|growing|grown"),
    ("DIR", r"up|down|higher|lower"),
    ("MOVE", _MOVES),
    ("ABS", r"absolute|abs|numerical|numeric|nominal"),
    ("LEVEL", r"amounts?|values?|figures?|levels?|stands?|stood"),
    ("CUR", r"rupees?|inr|rs"),
    *(("SCALE:" + name, rx) for name, rx in SCALES.items()),
    ("DEF", r"adjusted|normali[sz]ed|underlying|recurring|core|issuer|disclosed"),
    ("BASIS", r"(?:standalone|consolidated)(?: basis)?"),
    ("PREP", r"of|for|in|on|over|against|from|by|to|at|into|between|across|during|under|through|since|off|before|after"),
]  # fmt: skip
_MASTER = re.compile(
    "|".join(f"(?P<k{i}>\\b(?:{rx})(?![a-z]))" for i, (_, rx) in enumerate(_TOKENS))
    + r"|(?P<PCTSIGN>%)|(?P<CURSIGN>₹)|(?P<SLASH>[/÷×*+=<>])|(?P<COMMA>[,;&])|(?P<WORD>[^\W\d_]+)|(?P<SYMBOL>[^\w\s.,;:?!'\"()\[\]/-])"
)
_OPERATION = {"PCT", "YOY", "GROWTH", "GROW", "MOVE", "ABS", "LEVEL", "PP", "BPS", "DIR"}
_MONEY = {"SCALE", "CUR"}


@dataclass(frozen=True)
class Token:
    kind: str
    value: str


@dataclass(frozen=True)
class Ask:
    metric: str
    op: str = LEVEL
    scale: str = "crore"
    # A yearly series was requested ("growth"), not one endpoint-to-endpoint change.
    series: bool = False
    reports: tuple[str, ...] = ()

    @property
    def name(self):
        return self.metric + SUFFIX.get(self.op, "")


@dataclass
class Request:
    asks: list[Ask] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    error: str = ""
    rest: str = ""  # The question without its metric names.
    explicit: bool = False  # The wording states the operation or a level.
    moved: bool = False  # The wording names any operation at all, even an unresolved one.
    united: bool = False  # The wording names a currency or scale.
    fragment: "Clause | None" = None  # Operation or unit given without any metric.


@dataclass
class Clause:
    metrics: list[str] = field(default_factory=list)
    tokens: list[Token] = field(default_factory=list)
    joiner: str = ""
    op: str | None = None
    leading: bool = False
    series: bool = False
    scale: str | None = None
    money: bool = False
    years: frozenset[str] = frozenset()
    denied: set[str] = field(default_factory=set)
    denied_units: set[str] = field(default_factory=set)


class Unclear(Exception):
    """The question is understood but needs a decision from the reader."""


def tokenize(text, metric_patterns, company_patterns):
    """Return tokens and the text without metric names. Longer metric names win."""
    flat = re.sub("[-/]", " ", text)
    spans = []
    taken = [False] * len(text)
    for name, pattern in [*metric_patterns, *(("@company", p) for p in company_patterns)]:
        for m in pattern.finditer(flat):
            if not any(taken[m.start() : m.end()]):
                taken[m.start() : m.end()] = [True] * (m.end() - m.start())
                spans.append((m.start(), m.end(), Token("COMPANY" if name == "@company" else "METRIC", name)))
    rest = "".join(" " if used else ch for ch, used in zip(text, taken))
    tokens = [(start, token) for start, _, token in spans]
    for m in _MASTER.finditer(rest):
        group = m.lastgroup
        value = m[0]
        if group == "WORD":
            kind = "FILL" if value in FILLERS else "UNKNOWN"
        elif group == "SYMBOL":
            kind = "UNKNOWN"
        elif group.startswith("k"):
            kind = _TOKENS[int(group[1:])][0]
        else:
            kind = dict(PCTSIGN="PCT", CURSIGN="CUR", SLASH="CROSS", COMMA="SEP")[group]
        if kind.startswith("SCALE:"):
            kind, value = kind.split(":")
        tokens.append((m.start(), Token(kind, value)))
    return [t for _, t in sorted(tokens, key=lambda x: x[0])], rest


def _denied(tokens, i):
    """Read exactly one excluded phrase after a negation. Return (clause update, next index)."""
    word = tokens[i].value
    i += 1
    while i < len(tokens) and tokens[i].kind == "FILL":
        i += 1
    strict = word.startswith(("exclud", "without", "except", "ignoring"))
    ops, units, metrics = set(), set(), []
    if i < len(tokens) and tokens[i].kind == "BASIS":
        return ops, units, i + 1  # The basis resolver handles these.
    if i < len(tokens) and tokens[i].kind == "METRIC":
        if strict:
            raise Unclear(DEFINITION)
        while i < len(tokens) and tokens[i].kind in {"METRIC", "FILL"} | _OPERATION:
            i += 1
        return ops, units, i
    kinds = []
    while i < len(tokens) and tokens[i].kind in _OPERATION | _MONEY | {"FILL"}:
        kinds.append(tokens[i])
        i += 1
    if not kinds and i < len(tokens) and tokens[i] == Token("PREP", "in"):
        i += 1
        while i < len(tokens) and tokens[i].kind in _OPERATION | _MONEY | {"FILL"}:
            kinds.append(tokens[i])
            i += 1
    found = {t.kind for t in kinds}
    if found & _OPERATION:
        if found & _MONEY and found & {"PCT", "GROWTH"}:
            raise Unclear(CONTRADICTION)
        if found & {"PCT", "GROWTH", "GROW", "YOY"}:
            ops.add(GROWTH)
        elif found & {"MOVE", "DIR"}:
            ops.update({CHANGE} if found & (_MONEY | {"ABS"}) else {CHANGE, GROWTH, POINTS})
        elif found & {"ABS", "LEVEL"}:
            ops.add(LEVEL)
        if "PP" in found:
            ops.add(POINTS)
        return ops, units, i
    units = {t.value for t in kinds if t.kind == "SCALE"} or ({"INR"} if any(t.kind == "CUR" for t in kinds) else set())
    if units:
        return ops, units, i
    # An exclusion of something this grammar does not model must not be ignored.
    raise Unclear(DEFINITION if strict else CONTRADICTION)


def _operation(clause):
    """Decide the clause's own operation from its tokens."""
    kinds = [t.kind for t in clause.tokens]
    has = set(kinds)
    scales = list(dict.fromkeys(t.value for t in clause.tokens if t.kind == "SCALE"))
    if len(scales) > 1:
        raise Unclear(ASK_UNIT)
    clause.scale = scales[0] if scales else None
    clause.years = frozenset(t.value for t in clause.tokens if t.kind == "YEAR")
    if "BPS" in has:
        raise Unclear("Basis points are not calculated. Ask for the change in percentage points (1 point = 100 bps).")
    money = clause.money = bool(has & _MONEY)
    moves = has & {"MOVE", "GROW", "YOY"}
    relative = has & {"PCT", "GROWTH"}
    margin = bool(clause.metrics) and set(clause.metrics) <= MARGINS
    if "PP" in has:
        clause.op = POINTS
    elif relative and money:
        raise Unclear(PERCENT_UNIT)
    elif relative and "ABS" in has:
        raise Unclear(ASK_OPERATION)
    elif relative and (moves or "GROWTH" in has or "DIR" in has):
        clause.op = GROWTH
    elif relative:
        # "EBITDA percentage" names no movement. A margin is a percentage already.
        clause.op = LEVEL if clause.metrics and set(clause.metrics) <= RATIOS else PERCENT
    elif moves and (money or "ABS" in has):
        clause.op = POINTS if margin and not money else CHANGE
    elif has & {"GROW", "YOY"}:
        clause.op = GROWTH
    elif "MOVE" in has:
        clause.op = MOVE
    elif "DIR" in has:
        clause.op = DIRECTION
    elif has & {"ABS", "LEVEL"}:
        clause.op = LEVEL
    clause.series = bool(has & {"GROWTH", "GROW", "YOY"}) and "MOVE" not in has
    if clause.op and clause.metrics:
        first = next(i for i, k in enumerate(kinds) if k == "METRIC")
        clause.leading = any(k in _OPERATION for k in kinds[:first])


def _relations(clause):
    """Reject wording that relates two different metrics to each other."""
    if len(clause.metrics) == 1:
        # "As a percentage of the previous year" relates a metric to its own past.
        clause.tokens = [
            Token("PCT", t.value) if t.kind == "CROSS" and re.search("per ?cent", t.value) else t for t in clause.tokens
        ]
    seen = None
    linked = False
    for t in clause.tokens:
        if t.kind == "METRIC":
            if linked and seen and t.value != seen:
                raise Unclear(ASK_RELATION)
            seen, linked = t.value, False
        elif t.kind in ("PREP", "CROSS"):
            linked = True
        elif t.kind in ("COMPANY", "YEAR", "UNKNOWN"):
            linked = linked and t.kind == "YEAR"
    names = set(clause.metrics)
    if any(t.kind == "CROSS" for t in clause.tokens) and (len(names) > 1 or not names):
        raise Unclear(ASK_RELATION)


def _clauses(tokens):
    clauses = [Clause()]
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.kind == "SEP":
            if i + 1 < len(tokens) and tokens[i + 1].kind == "NEG":
                i += 1
                continue
            clauses.append(Clause(joiner=t.value))
        elif t.kind == "NEG":
            ops, units, i = _denied(tokens, i)
            clauses[-1].denied |= ops
            clauses[-1].denied_units |= units
            continue
        else:
            clauses[-1].tokens.append(t)
            if t.kind == "METRIC" and t.value not in clauses[-1].metrics:
                clauses[-1].metrics.append(t.value)
        i += 1
    return [c for c in clauses if c.tokens or c.denied or c.denied_units]


def _periods(named):
    """Years are shared by the whole question, so differing years per measure cannot be honoured."""
    moving = {GROWTH, CHANGE, POINTS, MOVE, PERCENT}
    dated = [c for c in named if c.years]
    for a, b in zip(dated, dated[1:]):
        if a.years == b.years or not {a.op, b.op} & moving:
            continue
        issuers = [{t.value for t in c.tokens if t.kind == "COMPANY"} for c in (a, b)]
        same = a.metrics == b.metrics
        if not same or ({a.op, b.op} <= moving and not (issuers[0] and issuers[1])):
            raise Unclear(PERIODS)


def _distribute(clauses):
    """Give each metric one operation. Lists share an operation only when it is unambiguous."""
    named = [c for c in clauses if c.metrics]
    _periods(named)
    extra = []
    for i, c in enumerate(clauses):
        if c.metrics or c.op in (None, DIRECTION):
            continue
        before = [x for x in clauses[:i] if x.metrics]
        if not before:
            if any(x.op not in (None, c.op) for x in named):
                raise Unclear(ASK_EACH)
            for x in named:
                x.op, x.series, x.money = c.op, c.series, x.money or c.money
            continue
        if before[-1].op == MOVE and c.op in (PERCENT, GROWTH, CHANGE):
            # "Did EBITDA rise or fall, and by what percentage?"
            before[-1].op, before[-1].money = GROWTH if c.op == PERCENT else c.op, c.money
            continue
        if c.op == LEVEL and all(x.op in (None, LEVEL) for x in before):
            continue
        waiting = []
        for x in reversed(before):
            if x.op is not None:
                break
            waiting.insert(0, x)
        if not waiting:  # "EBITDA growth and amount" asks for both measures of one metric.
            extra.append(replace(before[-1], op=c.op, series=c.series, scale=c.scale, denied=set(c.denied)))
            continue
        if c.joiner == "and" and sum(len(x.metrics) for x in waiting) == 1:
            extra.append(replace(waiting[0], op=c.op, series=c.series, scale=c.scale))
            waiting[0].op = LEVEL
            continue
        for x in waiting:
            x.op, x.series, x.money = c.op, c.series, x.money or c.money
    moving = {GROWTH, CHANGE, POINTS, MOVE, PERCENT}
    snapshot = [(c.op, c.leading, c.series, c.scale) for c in named]
    repeated = {m for c in named if c.op in moving for m in c.metrics}
    for i, c in enumerate(named):
        if c.op is not None or c.money or set(c.metrics) <= RATIOS or set(c.metrics) <= repeated:
            continue
        stated = {x[0] for x in snapshot if x[0] is not None}
        before = [x for x in snapshot[:i] if x[0] in moving]
        after = next((x for x in snapshot[i + 1 :] if x[0] is not None), None)
        later = bool(after) and after[0] in moving
        if before and before[-1][1]:  # "Growth in revenue, EBITDA and PAT"
            if {x[0] for x in snapshot if x[0] in moving} != {before[-1][0]}:
                raise Unclear(ASK_EACH)
            c.op, c.series, c.scale = before[-1][0], before[-1][2], c.scale or before[-1][3]
        elif before:
            raise Unclear(ASK_EACH)
        elif later and not after[1]:  # "Revenue and EBITDA growth"
            if len(stated) > 1:
                raise Unclear(ASK_EACH)
            c.op, c.series = after[0], after[2]
    return named + extra


def _scales(asks, clauses):
    """A trailing unit covers the amounts before it. A leading one covers only its own metric."""
    shared = [c.scale for c in clauses if not c.metrics and c.scale]
    own = {c.scale for c in clauses if c.metrics and c.scale}
    if len(set(shared)) > 1 or (shared and own - set(shared)):
        raise Unclear(ASK_UNIT)
    following = shared[0] if shared else None
    out = []
    for c in reversed(asks):
        following = c.scale or following
        out.insert(0, (c, following or "crore"))
    return out


def parse(text, metric_patterns, company_patterns):
    """Turn a normalized question into asks. Text must already have expanded fiscal years."""
    tokens, rest = tokenize(text, metric_patterns, company_patterns)
    request = Request(rest=rest)
    names = list(dict.fromkeys(t.value for t in tokens if t.kind == "METRIC"))
    request.unknown = sorted({t.value for t in tokens if t.kind == "UNKNOWN"})
    if set(names) & RATIOS and "ratio" in request.unknown:
        request.unknown.remove("ratio")
    # Plain levels, so that callers still know the subject when the wording is unclear.
    grows = any(t.kind == "GROWTH" for t in tokens)
    request.asks = [Ask(n, GROWTH if grows and n == "revenue" else LEVEL) for n in names]
    if request.unknown:
        return request
    try:
        if re.search(r"(?<!\d)(?:19|20)\d\d\s*[/-]\s*\d{2,4}\b", text):
            raise Unclear(SPAN)
        clauses = _clauses(tokens)
        for c in clauses:
            if any(t.kind == "DEF" for t in c.tokens) and (
                set(c.metrics) & (RATIOS | ISSUER | {"EBITDA", "EBIT"}) or not c.metrics
            ):
                raise Unclear(DEFINITION)
            if not c.metrics and set(names) & (ISSUER | {"EBITDA"}):
                if any(t.kind == "FILL" and t.value in ("calculated", "reported", "published") for t in c.tokens):
                    raise Unclear(DEFINITIONS)
            _relations(c)
            _operation(c)
        request.moved = any(c.op for c in clauses)
        request.united = any(c.money for c in clauses)
        if not names:
            stated = [c for c in clauses if c.op or c.scale]
            if len(stated) == 1:
                request.fragment = stated[0]
            return request
        for c in clauses:
            if len(c.metrics) > 1 and c.op in (GROWTH, CHANGE, POINTS, MOVE, PERCENT):
                raise Unclear(ASK_EACH)
        asks = []
        request.explicit = any(c.op not in (None, MOVE, DIRECTION) or c.money for c in clauses)
        for c, scale in _scales(_distribute(clauses), clauses):
            op = c.op or LEVEL
            for metric in c.metrics:
                this = op
                if metric in MARGINS and op == CHANGE:
                    if c.money:
                        raise Unclear(MARGIN_POINTS)
                    this = POINTS
                if this in c.denied and not (this == LEVEL and c.op is None):
                    raise Unclear(CONTRADICTION)
                amount = this == CHANGE or (this == LEVEL and metric not in RATIOS)
                if amount and (scale in c.denied_units or "INR" in c.denied_units):
                    raise Unclear(ASK_UNIT)
                ask = Ask(metric, this, scale, c.series)
                if ask not in asks:
                    asks.append(ask)
        request.asks = asks
        if any(a.op == GROWTH for a in asks) and all(a.op == GROWTH for a in asks):
            if any(c.scale for c in clauses):
                raise Unclear(PERCENT_UNIT)
    except Unclear as exc:
        request.error = str(exc)
    return request


_YEAR = r"(?:19|20)\d\d"
_PAIR = re.compile(
    rf"\bbetween\b[^,;]*?{_YEAR}[^,;]*?\band\b[^,;]*?{_YEAR}"
    rf"|{_YEAR}[^,;]*?(?:\b(?:to|through|vs\.?|versus|over|against|from|since|than|compared (?:to|with)|relative to)\b|-)[^,;]*?{_YEAR}"
)
_SPAN = re.compile(rf"({_YEAR})\s*(?:to|through|-)\s*({_YEAR})|\bfrom\s+({_YEAR})\b[^,;]*?\bto\s+({_YEAR})")
_BASE_YEAR = re.compile(
    rf"\b(?:vs\.?|versus|compared (?:to|with)|over|against|from|since|than|relative to)\s+({_YEAR})\b"
)


def schedule(asks, reports, question, available=()):
    """Attach reports to each ask. A change needs one year, or two consecutive ones."""
    for m in _SPAN.finditer(question):
        first, last = (int(y) for y in m.groups() if y)
        if first >= last:
            raise Unclear(ORDER)
    moving = {GROWTH, CHANGE, POINTS, MOVE, PERCENT}
    named = set(re.findall(rf"(?<!\d){_YEAR}\b", question))
    base = _BASE_YEAR.search(question)
    if base and named == {base[1]} and all(a.op in moving for a in asks):
        # "Growth over FY2025" names the comparative year, so the answer is for the next one.
        reports = [f"{k.rsplit('-', 1)[0]}-{int(k[-4:]) + 1}" for k in reports]
        if not set(reports) <= set(available):
            raise Unclear(ASK_PAIR)
    issuers = {}
    for key in reports:
        issuers.setdefault(key.rsplit("-", 1)[0], []).append(int(key[-4:]))
    several = all(len(set(years)) > 1 for years in issuers.values())
    pair = bool(_PAIR.search(question))
    out = []

    def latest_of_pairs():
        keys = []
        for issuer, years in issuers.items():
            years = sorted(set(years))
            if len(years) == 2 and years[1] - years[0] != 1 or len(years) > 2:
                return None
            keys.append(f"{issuer}-{years[-1]}")
        return tuple(keys)

    for ask in asks:
        op, keys = ask.op, tuple(reports)
        if op == DIRECTION:
            op = LEVEL if len(issuers) > 1 or several else MOVE
        if op == PERCENT:
            if not several:
                raise Unclear(ASK_OPERATION)
            op = GROWTH
        if op == MOVE:
            # Two named years show both values and the signed difference, so nothing is hidden.
            if several:
                op = LEVEL
            elif ask.metric in MARGINS:
                op = POINTS
            else:
                raise Unclear(RATIO_CHANGE if ask.metric in RATIOS else ASK_OPERATION)
        if op == POINTS and ask.metric not in MARGINS:
            raise Unclear("Percentage points apply to margins. " + ASK_OPERATION)
        if op == GROWTH and ask.metric in RATIOS:
            raise Unclear(MARGIN_POINTS if ask.metric in MARGINS else RATIO_CHANGE)
        if op == CHANGE and ask.metric in RATIOS:
            if not several:
                raise Unclear(RATIO_CHANGE)
            op = LEVEL
        if op == GROWTH:
            many = any(len(set(y)) > 2 for y in issuers.values())
            if several and (many or not ask.series or pair):
                chosen = latest_of_pairs()
                if chosen:
                    keys = chosen
                elif not (ask.series and many):
                    raise Unclear(ASK_PAIR)
        elif op in (CHANGE, POINTS):
            chosen = latest_of_pairs()
            if chosen:
                keys = chosen
            elif several:
                op = LEVEL
            else:
                raise Unclear(ASK_PAIR)
        item = replace(ask, op=op, reports=keys)
        if item not in out:
            out.append(item)
    return out
