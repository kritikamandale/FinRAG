"""Local, conservative query normalization. Never infer a different company or unit."""

import re
from difflib import get_close_matches
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Intent(BaseModel):
    model_config = ConfigDict(frozen=True)
    query: str = Field(max_length=1800)
    reports: tuple[str, ...]
    basis: Literal["standalone", "consolidated"]
    metrics: tuple[str, ...]
    route: Literal["row", "passage", "none"]
    clarification: str = ""
    corrections: tuple[tuple[str, str], ...] = ()


WORDS = "compare revenue growth profitability inventory receivables payables margin current ratio expenses consolidated standalone working capital turnover earnings".split()


# Restrict spelling repair to one insertion/deletion/substitution or adjacent swap.
@lru_cache(maxsize=512)
def repair(word):
    if word in WORDS or len(word) < 5 or len(word) > 15:
        return word
    options = get_close_matches(word, WORDS, n=2, cutoff=0.8)
    if len(options) != 1:
        return word
    target = options[0]
    if len(target) == len(word):
        diff = [i for i, (a, b) in enumerate(zip(word, target)) if a != b]
        if len(diff) == 1 or (
            len(diff) == 2
            and diff[1] == diff[0] + 1
            and word[diff[0] : diff[1] + 1][::-1] == target[diff[0] : diff[1] + 1]
        ):
            return target
    elif abs(len(target) - len(word)) == 1:
        longer, shorter = sorted((word, target), key=len, reverse=True)
        if any(longer[:i] + longer[i + 1 :] == shorter for i in range(len(longer))):
            return target
    return word


def normalize(text):
    q = " ".join(text.lower().replace("–", "-").replace("’", "'").split())
    changes = []

    def correct(m):
        old = m[0]
        new = "compare" if old == "compair" else repair(old)
        if new != old:
            changes.append((old, new))
        return new

    q = re.sub(r"\b[a-z]+\b", correct, q)
    for rx, replacement in [
        (r"^(?:can|could|would) you (?:please )?", ""),
        (r"\b(?:top line|topline)\b", "revenue"),
        (r"\b(?:bottom line|bottomline|earnings after tax)\b", "profit after tax"),
        (r"\bnet profit margins\b", "net profit margin"),
        (r"\byear[- ]on[- ]year\b", "yoy"),
        (
            r"\b(?:how profitable (?:was|were)|profitability of)\b",
            "net profit margin of",
        ),
        (
            r"\b(?:which company (?:is )?(?:manages?|managing) (?:its )?inventory (?:the )?most efficiently)\b",
            "which company has the highest inventory turnover",
        ),
        (r"\b(?:vs\.?|versus)\b", "and"),
        (r"\b(\w+)'s\b", r"\1"),
    ]:
        q = re.sub(rx, replacement, q)
    return q, tuple(changes)


def clarify(s):
    if s["blocked"]:
        return ""
    if s["invalid"]:
        if "standalone" in s["q"] and "consolidated" in s["q"]:
            return "Choose one reporting basis, consolidated or standalone."
        return "Choose a fiscal year available in the report library."
    if (
        s["kind"] == "none"
        and re.search(
            r"\b(?:compare|better|performance|margins?|profit|financials|ratios?)\b",
            s["q"],
        )
        and not s["metrics"]
    ):
        return "Which metric should I compare? Try revenue growth, net profit margin or current ratio."
    return ""
