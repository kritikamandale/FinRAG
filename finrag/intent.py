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
SAFE_FORMS = set(WORDS) | {
    w + suffix
    for w in WORDS
    for suffix in ("s", "d", "ed")
} | {w[:-1] for w in WORDS if w.endswith("s") and len(w) > 4} | {
    "comparing",
    "compared",
    "expense",
    "margins",
    "ratios",
    "revenues",
    "earnings",
    "earning",
    "working",
    "turnovers",
    "leveraged",
    "leverage",
    "profitable",
    "liquid",
    "liquidity",
}


# Restrict spelling repair to one insertion/deletion/substitution or adjacent swap.
@lru_cache(maxsize=512)
def repair(word):
    if word in SAFE_FORMS or len(word) < 5 or len(word) > 15:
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


_QUOTES = str.maketrans("’‘“”", "''\"\"")


def plain(text):
    """Lower-case text with typographic dashes, arrows and quotes reduced to one form."""
    text = re.sub("[‐‑‒–—−]", "-", text.lower())
    return fiscal(" ".join(re.sub("[→⇒]", " to ", text).translate(_QUOTES).split()))


def fiscal(text):
    """Other ways to write a fiscal year, such as FY'25, F.Y. 2025, fiscal 25 or '25, as fy25."""
    text = re.sub(r"\bf\.? ?y\.?(?=[ '.-]*\d)", "fy", text)
    text = re.sub(r"\bfy[ '.-]+(?=\d)", "fy", text)
    text = re.sub(r"\b(?:fiscal|financial)(?: year)?[ '-]*(?=(?:20)?\d\d\b)", "fy", text)
    # Every covered company closes its year on 31 March, so that date names the fiscal year.
    ended = r"\b(?:(?:the )?(?:fiscal |financial )?year end(?:ed|ing)|as (?:at|on|of)) (?:31(?:st)? march|march 31(?:st)?|march),? "
    text = re.sub(ended + r"(?=20\d\d\b)", "fy", text)
    return re.sub(r"(?<![\w'])'(?=\d\d\b)", "fy", text)


def normalize(text):
    q = plain(text)
    changes = []

    def correct(m):
        old = m[0]
        new = "compare" if old == "compair" else repair(old)
        if new != old:
            changes.append((old, new))
        return new

    q = re.sub(r"\b[a-z]+\b", correct, q)
    for rx, replacement in [
        (r"^(?:can|could|would) you (?:please )?(?:(?:share|provide|give me|show me|tell me) (?:the |what (?:was|is|were) (?:the )?)?)?", ""),
        (r"^(?:please )?(?:tell me|share|provide|show me) (?:the |what (?:was|is|were) (?:the )?)?", ""),
        (r"\b(?:top line|topline)\b", "revenue"),
        (r"\b(?:bottom line|bottomline|earnings after tax)\b", "profit after tax"),
        (r"\bnet profit margins\b", "net profit margin"),
        (r"\byear[- ]on[- ]year\b", "yoy"),
        (r"\bd\s*/\s*e(?: ratio)?\b", "debt to equity"),
        (r"\bdebt\s*[/\-]\s*(?:to\s*[/\-]\s*)?equity(?: ratio)?\b", "debt to equity"),
        (r"\bdebt to equity ratio\b", "debt to equity"),
        (r"\bacid[- ]test(?: ratio)?\b", "quick ratio"),
        (
            r"\b(?:how leveraged (?:is|are|was|were))\b",
            "debt to equity of",
        ),
        (
            r"\b(?:how profitable (?:is|are|was|were)|(?:what (?:is|was) (?:the )?)?profitability of)\b",
            "net profit margin of",
        ),
        (
            r"\bwhat percentage of (?:its|their|the )?(?:revenue|sales) (?:becomes?|turns into|is) (?:net profit|pat|profit after tax)\b",
            "net profit margin",
        ),
        (
            r"\bwhat percentage of ([a-z][a-z\s]{1,30}?)'? (?:revenue|sales) (?:becomes?|turns into|is) (?:net profit|pat|profit after tax)\b",
            r"net profit margin of \1",
        ),
        (
            r"\b(?:which company (?:is )?(?:manages?|managing) (?:its )?inventory (?:the )?most efficiently)\b",
            "which company has the highest inventory turnover",
        ),
        (r"\b(?:vs\.?|versus)\b", "and"),
        (r"\b(\w+)'s\b", r"\1"),
    ]:
        q = re.sub(rx, replacement, q)
    return q.strip(), tuple(changes)


def clarify(s):
    if s["blocked"]:
        return ""
    if s.get("invalid_reason"):
        return s["invalid_reason"]
    if s["invalid"]:
        if s.get("basis_conflict"):
            return "Choose one reporting basis, consolidated or standalone."
        return "Choose a fiscal year available in the report library."
    if s["kind"] == "none" and s.get("op_error"):
        return s["op_error"]
    if s["kind"] == "none" and not s["metrics"]:
        if re.search(r"\boperating (?:profit|income)\b(?! margin)", s["q"]):
            return "These statements print no operating profit. Ask for EBIT, which is PBT plus finance costs, or for EBITDA."
        if re.search(r"\bprofits?\b(?! margin)", s["q"]) and not re.search(r"\b(?:compare|better|best|ratios?)\b", s["q"]):
            return "Which profit do you need? Ask for PBT, profit before tax, or PAT, profit after tax."
        if re.search(r"\b(?:operating profit margin|operating margin)\b", s["q"]):
            return "Operating profit margin is not supported directly. Try EBIT margin, EBITDA margin, gross margin or net profit margin."
        if re.search(r"\bliquidity\b", s["q"]):
            return "Which liquidity metric should I check? Try current ratio, quick ratio or working capital."
        if re.search(
            r"\b(?:compare|better|performance|margins?|profit|financials|ratios?)\b",
            s["q"],
        ):
            return "Which metric should I compare? Try revenue growth, net profit margin or current ratio."
    if (
        s["kind"] == "none"
        and s["metrics"]
        and re.search(r"\b(?:better|best|performed better|outperform\w*)\b", s["q"])
    ):
        return (
            "Higher or lower values depend on business context for this metric. "
            "Ask for the highest or lowest value instead."
        )
    if s["kind"] == "none" and s["metrics"] and s["unresolved"]:
        words = ", ".join(s["unresolved"][:4])
        return f"These words are not recognised in a figures question: {words}. Name the company, fiscal year and metric."
    if s["kind"] == "none" and not s["metrics"] and (s["names"] or s["request"].fragment):
        return "Ask a full question with the company, fiscal year and metric, for example Berger FY2025 revenue growth."
    return ""
