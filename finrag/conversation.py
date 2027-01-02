"""Resolve explicit follow-ups from bounded, client-held scope. Never replay answers."""

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from . import operations, spelling
from .intent import normalize
from .research import (
    ALIASES,
    COMPANY_PATTERNS,
    METRIC_DIRECTION,
    METRIC_PATTERNS,
    METRICS,
    URLS,
    _normalize_years,
    _resolve_basis,
    plan,
)

# "Revenue growth? And EBITDA?" asks for EBITDA growth. Balances and ratios keep their own level.
FLOWS = {"revenue", "net sales", "EBIT", "EBITDA", "PBT", "PAT"} | operations.ISSUER
WORDING = {
    operations.LEVEL: "amount",
    operations.GROWTH: "growth",
    operations.CHANGE: "absolute change",
    operations.POINTS: "percentage point change",
    operations.MOVE: "change",
    operations.DIRECTION: "change",
    operations.PERCENT: "percentage",
}
WINDOW = re.compile(r"\b(?:last|previous|past) (two|three|four|five|\d{1,2}) (?:fiscal )?years?\b")
LEAD = r"^(?:(?:now|also|and|then|please|ok|okay|so)\b[, ]*)*"
ACTIONS = [
    ("add", re.compile(LEAD + r"(?:add|include|bring in|compare (?:it |that |this |them )?with)\b")),
    ("remove", re.compile(LEAD + r"(?:remove|drop|exclude|without|take out|leave out)\b")),
    ("only", re.compile(LEAD + r"(?:show |keep )?(?:only|just)\b")),
    ("switch", re.compile(LEAD + r"(?:switch(?: it| that| them)? to|change(?: it| that| them)? to|use)\b")),
]
CUE = re.compile(LEAD + r"(?:how about|what about|same(?: for)?)\b|^(?:and|also)\b|\b(?:its|their|those|them|these companies)\b")
# Rankings, trends and causes keep their wording and are handled after the structured follow-ups.
OPEN = re.compile(
    r"\b(?:better|best|highest|lowest|largest|biggest|smallest|strongest|trends?|over time|why|explain|how did"
    r"|(?:that|this|the same) (?:fiscal )?year)\b"
)


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reports: list[str] = Field(min_length=1, max_length=35)
    metrics: list[str] = Field(max_length=12)
    basis: Literal["standalone", "consolidated"]
    focus_report: str | None = None
    scale: Literal["crore", "lakh", "million", "billion", "thousand"] | None = None


def _matched_companies(text):
    return [c for c, rx in ALIASES.items() if re.search(r"\b(?:" + rx + r")\b", text)]


LEAD = re.compile(r"^(?:(?:and|also|but|then|now|so|plus|ok|okay|please)\b[ ,]*)+")


def _split(name):
    """Read a result label back into its metric and operation."""
    if name.endswith(" growth"):
        return name[: -len(" growth")], operations.GROWTH
    if name.endswith(" change"):
        metric = name[: -len(" change")]
        return metric, operations.POINTS if metric in operations.MARGINS else operations.CHANGE
    return name, operations.LEVEL


def _spoken(metric):
    """The label "cash" alone is not a metric name, because it also starts "cash flow"."""
    return "cash and cash equivalents" if metric == "cash" else metric


def _phrase(asks):
    """Write asks as a question the grammar reads back to exactly the same asks."""
    scales = {a.scale for a in asks}
    if all(a.op == operations.LEVEL for a in asks) and scales <= {"crore"}:
        return " and ".join(_spoken(a.metric) for a in asks)
    parts = []
    for a in asks:
        ratio = a.metric in operations.RATIOS
        words = _spoken(a.metric) + ("" if ratio and a.op == operations.LEVEL else " " + WORDING[a.op])
        money = a.op == operations.CHANGE or (a.op == operations.LEVEL and not ratio)
        parts.append(words + (f" in {a.scale}" if money and a.scale != "crore" else ""))
    return ", ".join(parts)


def _parse(text):
    return operations.parse(_normalize_years(text), METRIC_PATTERNS, COMPANY_PATTERNS)


def _follow(q, previous):
    """Apply a closed-vocabulary follow-up to the previous scope.

    Returns None when the text is not such a follow-up. Every word must be understood, and a
    qualifier that cannot be applied leads to a question back instead of being dropped.
    """
    if not previous.metrics or OPEN.search(q):
        return None
    action, text = "", q
    for name, rx in ACTIONS:
        if m := rx.match(q):
            action, text = name, q[m.end() :].strip()
            break
    # Behind a metric name, a leading "and" would read as a second request.
    text = LEAD.sub("", text)
    current = list(dict.fromkeys(previous.reports))
    held = [operations.Ask(*_split(m), previous.scale or "crore") for m in previous.metrics]
    unclear = (q, current)
    request = _parse(text)
    named = _matched_companies(text)
    unknown = set(request.unknown) - {"add", "remove"}
    if named:
        unknown -= {"ltd", "limited"}
    if unknown:
        return unclear if action and named else None
    if request.unknown:  # Two instructions in one message, such as "remove Berger and add Indigo".
        return unclear
    if request.asks and not action and not CUE.search(q):
        return None
    years = sorted({int(y) for y in re.findall(r"(?<!\d)((?:19|20)\d\d)\b", _normalize_years(text))})
    window = WINDOW.search(text)
    if window:
        size = int({"two": "2", "three": "3", "four": "4", "five": "5"}.get(window[1], window[1]))
        end = max(years or [int(k[-4:]) for k in current])
        years = list(range(end - size + 1, end + 1)) if 1 <= size <= 5 else []
    elif re.search(r"\byears\b", text):
        return None
    elif not years and re.search(r"\blatest\b", text):
        years = [2026]
    switched = bool(re.search(r"\b(?:standalone|consolidated)\b", text))
    if not (request.asks or named or years or switched or request.moved or request.united or request.error):
        return None
    basis = _resolve_basis(text)[0] if switched else previous.basis

    # What to measure.
    if request.error:
        return (q if request.asks else f"{_spoken(held[0].metric)} {text}"), current
    if request.asks:
        shared = {a.op for a in held}
        moved = shared.pop() if len(shared) == 1 else operations.LEVEL
        asks = []
        for a in request.asks:
            if not request.moved and not request.united:
                kin = FLOWS if moved in (operations.GROWTH, operations.CHANGE) else operations.MARGINS
                a = operations.replace(a, op=moved if a.metric in kin else operations.LEVEL)
            asks.append(a if request.united else operations.replace(a, scale=previous.scale or "crore"))
        if action == "add":
            asks = held + [a for a in asks if a.name not in previous.metrics]
        elif action == "remove":
            dropped = {a.metric for a in asks}
            asks = [a for a in held if a.metric not in dropped]
            if not asks or request.moved:
                return unclear
    elif request.moved or request.united:
        if action in ("add", "remove") and request.moved:
            return unclear  # It could mean the new company or every company.
        if "both" in text.split() and len(held) != 2:
            return unclear
        asks = []
        for a in held:
            # The fragment is read once per metric, so no metric is ever left behind.
            one = _parse(f"{_spoken(a.metric)} {text}".lower())
            if one.error or len(one.asks) != 1:  # Never keep one of several readings.
                return f"{_spoken(a.metric)} {text}", current
            new = one.asks[0]
            if not request.moved:
                if a.op == operations.GROWTH:
                    return f"{a.metric} change", current
                new = operations.replace(new, op=a.op)
            elif not request.united:
                new = operations.replace(new, scale=a.scale)
            asks.append(new)
        asks = list(dict.fromkeys(asks))
    else:
        asks = held

    # Which reports.
    companies = list(dict.fromkeys(k.split("-")[0] for k in current))
    active = sorted({int(k[-4:]) for k in current})
    updated = current
    if action == "add" and named:
        if years and years != active:
            return unclear
        updated = current + [f"{c}-{y}" for c in named for y in active]
    elif action == "remove" and named:
        updated = [k for k in current if k.split("-")[0] not in named]
        companies = [c for c in companies if c not in named]
    elif action == "only" and named:
        updated = [k for k in current if k.split("-")[0] in named]
        companies = [c for c in companies if c in named]
    elif named:
        companies = named
        updated = [f"{c}-{y}" for c in named for y in active]
    if not updated:
        return unclear
    if years and action != "add":
        updated = [f"{c}-{y}" for c in companies for y in years]
    question = f"{_phrase(asks)} {basis}"
    updated = list(dict.fromkeys(updated))
    outside = sorted({k[-4:] for k in updated if k not in URLS})
    if outside:  # Left in the question, so that the reader is told which year is not covered.
        return f"{question} fy{outside[0]}", current
    return question, updated


def reconsider(question, keys, previous, search, first):
    """Read a question again with its spelling corrected. Returns None when that does not help.

    search answers a resolved question. The second reading counts when it finds evidence or when it
    leads to a precise question back. Otherwise the first answer stands. When the first reading only
    found text, the second must find figures: "current assetss" is a figure, not a topic.
    """
    again = None if first["results"] else spelling.reread(question, wordings=not first["sources"])
    if not again:
        return None
    try:
        resolved, scope = resolve(again, keys, previous)
    except ValueError:
        return None
    result = search(resolved, scope)
    if first["sources"] and not result["results"]:
        return None
    if not result["sources"] and not re.search(r"\b(?:Which|Say whether|Choose one)\b", result["answer"]):
        return None
    return resolved, scope, dict(result, read_as=again)


def resolve(question, keys, previous):
    if previous is None:
        return question, keys
    if (
        any(k not in URLS for k in previous.reports)
        or any(m not in METRICS and _split(m)[0] not in METRICS for m in previous.metrics)
        or (previous.focus_report is not None and previous.focus_report not in URLS)
    ):
        raise ValueError("Invalid context")
    q, _ = normalize(question)
    clean_q = q.rstrip("?.! ").strip()
    if followed := _follow(clean_q, previous):
        return followed
    current = list(dict.fromkeys(previous.reports))
    active_years = sorted({int(k[-4:]) for k in current})
    held = [operations.Ask(*_split(m), previous.scale or "crore") for m in previous.metrics]
    metrics_phrase = _phrase(held)

    # Referenced decline follow-ups require an unambiguous prior focus report.
    if re.fullmatch(
        r"(?:explain|what drove|why)(?: was)? (?:the )?(?:biggest|largest|steepest) (?:decline|drop|fall)",
        clean_q,
    ):
        if previous.focus_report:
            topic = " and ".join(dict.fromkeys(a.metric for a in held)) or "performance"
            return (
                f"why did {topic} decline {previous.basis}".strip(),
                [previous.focus_report],
            )
        return question, keys

    # Referenced year follow-ups ("that year") require a single unambiguous year.
    if re.search(r"\b(?:that|this|the same) (?:fiscal )?year\b", clean_q):
        if previous.focus_report:
            target = [previous.focus_report]
        elif len(active_years) == 1:
            target = current
        else:
            return question, keys
        updated_q = re.sub(r"\b(?:that|this|the same) (?:fiscal )?year\b", "", clean_q)
        if "standalone" not in updated_q and "consolidated" not in updated_q:
            updated_q += " " + previous.basis
        return " ".join(updated_q.split()), target

    if not re.search(
        r"^(?:and\b|how about|what about|same\b|why\b|explain (?:why|that|it)|which (?:one|of them)|(?:in )?fy\s*\d{2,4}(?:[-/]\d{2,4})?[?.!]*$)|\b(?:their|those|them|these companies|previous years?)\b",
        q,
    ):
        return question, keys
    q = clean_q
    q = re.sub(r"^(?:and |how about |what about |same (?:for )?)", "", q)
    q = re.sub(r"\b(?:their|those|them|these companies)\b", " ", q)
    if re.search(r"^which (?:one|of )?\s*(?:performed|did|was) better\b", q):
        if previous.metrics and all(
            METRIC_DIRECTION.get(a.metric) == "higher_preferred" for a in held
        ):
            q = re.sub(
                r"^which (?:one|of )?\s*(?:performed|did|was) better\b", "highest", q
            )
    if "standalone" not in q and "consolidated" not in q:
        q += " " + previous.basis
    parsed = plan(dict(question=q, keys=current, cloud=False))
    if not parsed["metrics"] and previous.metrics and not parsed["blocked"]:
        remainder = set(parsed["unresolved"]) - {"why", "explain", "that", "better"}
        if not remainder and not re.search(
            r"\b(?:performance|profit|margin|growth|ratio|expenses)\b", q
        ):
            q += " " + metrics_phrase
    return " ".join(q.split()), current


def _focus_report(keys, results):
    if len(keys) == 1:
        return keys[0]
    if not results:
        return None
    # Prefer unambiguous steepest negative YoY delta within same company & metric.
    deltas = []
    by_series = {}
    for r in results:
        by_series.setdefault((r["report"].split("-")[0], r["metric"]), []).append(r)
    for series in by_series.values():
        ordered = sorted(series, key=lambda r: r["report"])
        for prev, curr in zip(ordered, ordered[1:]):
            diff = Decimal(curr["value"]) - Decimal(prev["value"])
            if diff < 0:
                deltas.append((diff, curr["report"]))
    if deltas:
        deltas.sort(key=lambda x: x[0])
        if len(deltas) == 1 or deltas[0][0] < deltas[1][0]:
            return deltas[0][1]
    # Otherwise, single strictly negative growth value if unique.
    neg_growth = sorted(
        (
            (Decimal(r["value"]), r["report"])
            for r in results
            if r["metric"].endswith((" growth", " change")) and Decimal(r["value"]) < 0
        ),
        key=lambda x: x[0],
    )
    if neg_growth and (len(neg_growth) == 1 or neg_growth[0][0] < neg_growth[1][0]):
        return neg_growth[0][1]
    return None


def scope_for(question, keys, result):
    if not result["sources"]:
        return None
    p = plan(dict(question=question, keys=keys, cloud=False))
    metrics = list(dict.fromkeys(r["metric"] for r in result["results"]))
    if not metrics:
        metrics = p["metrics"]
    if p["invalid"] or len(metrics) > 12:
        return None
    focus = _focus_report(p["keys"], result["results"])
    scales = {r["unit"].removeprefix("INR ") for r in result["results"] if r["unit"].startswith("INR ")}
    return Scope(
        reports=p["keys"], metrics=metrics, basis=p["basis"], focus_report=focus, scale=scales.pop() if len(scales) == 1 else None
    ).model_dump()
