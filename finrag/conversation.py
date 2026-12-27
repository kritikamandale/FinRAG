"""Resolve explicit follow-ups from bounded, client-held scope. Never replay answers."""

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .intent import normalize
from .research import ALIASES, METRIC_DIRECTION, METRICS, URLS, plan


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reports: list[str] = Field(min_length=1, max_length=35)
    metrics: list[str] = Field(max_length=12)
    basis: Literal["standalone", "consolidated"]
    focus_report: str | None = None


def _matched_companies(text):
    return [c for c, rx in ALIASES.items() if re.search(r"\b(?:" + rx + r")\b", text)]


def resolve(question, keys, previous):
    if previous is None:
        return question, keys
    if (
        any(k not in URLS for k in previous.reports)
        or any(m not in METRICS for m in previous.metrics)
        or (previous.focus_report is not None and previous.focus_report not in URLS)
    ):
        raise ValueError("Invalid context")
    q, _ = normalize(question)
    clean_q = q.rstrip("?.! ").strip()
    current = list(dict.fromkeys(previous.reports))
    active_years = sorted({int(k[-4:]) for k in current})
    active_companies = list(dict.fromkeys(k.split("-")[0] for k in current))
    metrics_phrase = " and ".join(previous.metrics)

    # Company add / include / compare-with follow-ups.
    add_match = re.fullmatch(
        r"(?:now |also )?(?:include|add|bring in|compare with)\s+(.+)", clean_q
    )
    if add_match and previous.metrics:
        added = _matched_companies(add_match[1])
        if added:
            updated = list(
                dict.fromkeys(
                    current
                    + [
                        f"{c}-{y}"
                        for c in added
                        for y in active_years
                        if f"{c}-{y}" in URLS
                    ]
                )
            )
            return f"{metrics_phrase} {previous.basis}".strip(), updated

    # Company remove / drop / exclude follow-ups.
    remove_match = re.fullmatch(
        r"(?:now )?(?:remove|drop|exclude|without)\s+(.+)", clean_q
    )
    if remove_match and previous.metrics:
        removed = set(_matched_companies(remove_match[1]))
        if removed:
            updated = [k for k in current if k.split("-")[0] not in removed]
            if updated:
                return f"{metrics_phrase} {previous.basis}".strip(), updated

    # Single-company restriction follow-ups (only when text names companies, not basis/years).
    only_match = re.fullmatch(r"(?:show |keep )?only\s+(.+)", clean_q)
    if only_match and previous.metrics and not re.search(r"\b(?:standalone|consolidated|years?|fy)\b", only_match[1]):
        kept = set(_matched_companies(only_match[1]))
        if kept:
            updated = [k for k in current if k.split("-")[0] in kept]
            if updated:
                return f"{metrics_phrase} {previous.basis}".strip(), updated

    # Period window narrowing follow-ups.
    window_match = re.fullmatch(
        r"(?:show |keep )?(?:only )?(?:the )?(?:last|previous|past) (two|three|four|five|\d{1,2}) (?:fiscal )?years?",
        clean_q,
    )
    if window_match and previous.metrics:
        size = int(
            {"two": "2", "three": "3", "four": "4", "five": "5"}.get(
                window_match[1], window_match[1]
            )
        )
        if 1 <= size <= 5:
            end = max(active_years)
            updated = list(
                dict.fromkeys(
                    f"{c}-{y}"
                    for c in active_companies
                    for y in range(end - size + 1, end + 1)
                )
            )
            if updated and all(k in URLS for k in updated):
                return f"{metrics_phrase} {previous.basis}".strip(), updated

    # Reporting basis switch follow-ups.
    basis_match = re.fullmatch(
        r"(?:switch to|use|show|change to|only)\s+(standalone|consolidated)(?: basis)?",
        clean_q,
    )
    if basis_match and previous.metrics:
        return f"{metrics_phrase} {basis_match[1]}".strip(), current

    # Referenced decline follow-ups require an unambiguous prior focus report.
    if re.fullmatch(
        r"(?:explain|what drove|why)(?: was)? (?:the )?(?:biggest|largest|steepest) (?:decline|drop|fall)",
        clean_q,
    ):
        if previous.focus_report:
            topic = metrics_phrase or "performance"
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
            METRIC_DIRECTION.get(m) == "higher_preferred" for m in previous.metrics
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
            if r["metric"] == "revenue growth" and Decimal(r["value"]) < 0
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
    return Scope(
        reports=p["keys"], metrics=metrics, basis=p["basis"], focus_report=focus
    ).model_dump()
