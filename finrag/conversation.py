"""Resolve explicit follow-ups from bounded, client-held scope. Never replay answers."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .intent import normalize
from .research import METRICS, URLS, plan


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reports: list[str] = Field(min_length=1, max_length=35)
    metrics: list[str] = Field(max_length=12)
    basis: Literal["standalone", "consolidated"]


def resolve(question, keys, previous):
    if previous is None:
        return question, keys
    if any(k not in URLS for k in previous.reports) or any(
        m not in METRICS for m in previous.metrics
    ):
        raise ValueError("Invalid context")
    q, _ = normalize(question)
    if not re.search(
        r"^(?:and\b|how about|what about|same\b|why\b|explain (?:why|that|it)|which (?:one|of them)|(?:in )?fy\s*\d{2,4}[?.!]*$)|\b(?:their|those|them|these companies|previous years?)\b",
        q,
    ):
        return question, keys
    current = list(dict.fromkeys(previous.reports))
    q = re.sub(r"^(?:and |how about |what about |same (?:for )?)", "", q)
    q = re.sub(r"\b(?:their|those|them|these companies)\b", " ", q)
    q = re.sub(r"^which (?:one|of )\s*(?:performed|did|was) better\b", "highest", q)
    if "standalone" not in q and "consolidated" not in q:
        q += " " + previous.basis
    parsed = plan(dict(question=q, keys=current, cloud=False))
    if not parsed["metrics"] and previous.metrics and not parsed["blocked"]:
        remainder = set(parsed["unresolved"]) - {"why", "explain", "that", "better"}
        if not remainder and not re.search(
            r"\b(?:performance|profit|margin|growth|ratio|expenses)\b", q
        ):
            q += " " + " and ".join(previous.metrics)
    return q.strip(), current


def scope_for(question, keys, result):
    if not result["sources"]:
        return None
    p = plan(dict(question=question, keys=keys, cloud=False))
    metrics = list(dict.fromkeys(r["metric"] for r in result["results"]))
    if not metrics:
        metrics = p["metrics"]
    if p["invalid"] or len(metrics) > 12:
        return None
    return Scope(reports=p["keys"], metrics=metrics, basis=p["basis"]).model_dump()
