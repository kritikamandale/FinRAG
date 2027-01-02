"""Random typing mistakes in questions with known answers. A typo may lead to a refusal, never to another figure.

    python -m evaluation.typos [part parts [seed]]
"""

import random
import re
import sys
from collections import Counter

from finrag import conversation
from finrag.paints import NAMES
from finrag.research import ask

COMPANY = ["Asian Paints", "Berger Paints", "Kansai Nerolac", "Indigo Paints", "Akzo Nobel India", "Shalimar Paints", "Sirca Paints"]
MEASURE = [
    "revenue", "revenue growth", "profit after tax", "profit before tax", "net profit margin", "EBITDA", "EBITDA margin", "EBIT",
    "return on equity", "current ratio", "quick ratio", "total assets", "current assets", "current liabilities", "inventory",
    "cash and cash equivalents", "operating cash flow", "trade receivables", "finance costs", "depreciation", "working capital",
]  # fmt: skip
FORMS = ["{c} {m} FY{y}", "What was the {m} of {c} in {y}?", "show me {c} {m} for FY{y}", "{c} standalone {m} in FY{y}"]
LATEST = [f"{key}-2026" for key in NAMES]


def mistype(word, rng):
    at = rng.randrange(len(word))
    kind = rng.choice(("drop", "double", "swap", "near", "extra"))
    letter = rng.choice("abcdefghijklmnopqrstuvwxyz")
    if kind == "drop":
        return word[:at] + word[at + 1 :]
    if kind == "double":
        return word[:at] + word[at] + word[at:]
    if kind == "swap" and at + 1 < len(word):
        return word[:at] + word[at + 1] + word[at] + word[at + 2 :]
    return word[:at] + letter + word[at + (kind == "near") :]


def answer(question, keys=LATEST, context=None):
    """What a caller of the API gets."""
    resolved, scope = conversation.resolve(question, keys, context)
    result = ask(resolved, scope)
    second = conversation.reconsider(question, keys, context, ask, result)
    return second[2] if second else result


def figures(result):
    return sorted((r["report"], r["metric"], r["basis"], r["value"]) for r in result["results"])


def run(part=0, parts=1, total=600, seed=11):
    """Counts of right answers, refusals and answers about something else, with the latter in full."""
    rng, counts, other = random.Random(seed), Counter(), []
    for n in range(total):
        question = rng.choice(FORMS).format(c=rng.choice(COMPANY), m=rng.choice(MEASURE), y=rng.randint(2022, 2026))
        words = [m for m in re.finditer("[A-Za-z]+", question) if len(m[0]) > 3]
        spot = rng.choice(words)
        typed = question[: spot.start()] + mistype(spot[0], rng) + question[spot.end() :]
        if n % parts != part:
            continue
        right = figures(ask(question, LATEST))
        if not right:
            continue
        got = answer(typed)
        kind = "right" if figures(got) == right else "refused" if not got["sources"] else "other"
        counts[kind] += 1
        if kind == "other":
            other.append((typed, question, got.get("read_as"), figures(got)[:2]))
    return counts, other


if __name__ == "__main__":
    part, parts, seed = [*map(int, sys.argv[1:]), *(0, 1, 11)[len(sys.argv) - 1 :]]
    counts, other = run(part, parts, seed=seed)
    print(dict(counts))
    for row in other:
        print("OTHER", *row, sep=" | ")
