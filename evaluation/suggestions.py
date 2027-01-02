"""Do the suggestions for questions in everyday words fit what was meant?

    python -m evaluation.suggestions tuning|"held out"
"""

import json
import sys
from pathlib import Path

from finrag import suggest
from finrag.paints import NAMES
from finrag.research import ask

LATEST = [f"{key}-2026" for key in NAMES]


def check(name):
    """Rows of (right, question, suggestions, expected). Right means one fits, or none when none should come."""
    rows = []
    for question, expected in json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))[name]:
        shown = suggest.suggestions(question, lambda q: ask(q, LATEST))
        fits = any(e in s for e in expected for s in shown) if expected else not shown
        rows.append((fits, question, shown, expected))
    return rows


if __name__ == "__main__":
    rows = check(sys.argv[1] if len(sys.argv) > 1 else "tuning")
    for fits, question, shown, expected in rows:
        print("OK " if fits else "-- ", question, "=>", shown, "" if fits else expected)
    for wanted, label in ((True, "should suggest"), (False, "should stay silent")):
        part = [r for r in rows if bool(r[3]) == wanted]
        print(label, sum(r[0] for r in part), "of", len(part))
