"""Regression set for what a figures question asks for: levels, growth, changes, units and follow-ups.

    python evaluation/operations.py            compare every case with the reviewed expectation
    python evaluation/operations.py --write    rewrite the expectations (read the diff before keeping it)
"""

import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from finrag.conversation import Scope, resolve, scope_for  # noqa: E402
from finrag.research import ask  # noqa: E402

GOLD = Path(__file__).with_name("operations_gold.json")


def rows(answer):
    return [
        f"{r['report']} {r['basis']} | {r['metric']} | {Decimal(r['value']):.4f} {r['unit']}" for r in answer["results"]
    ]


def single(case):
    return rows(ask(case["question"], case["reports"]))


def conversation(case):
    """Expected rows of each turn. The scope is carried exactly as an API client carries it."""
    context, out = None, []
    for question in case["turns"]:
        resolved, keys = resolve(question, case["reports"], context)
        answer = ask(resolved, keys)
        out.append(rows(answer))
        scope = scope_for(resolved, keys, answer)
        context = Scope(**scope) if scope else context
    return out


def failures(gold, part=0, parts=1):
    work = [(single, c) for c in gold["single"]] + [(conversation, c) for c in gold["conversations"]]
    return [
        (case, got)
        for run, case in work[part::parts]
        if (got := run(case)) != case["expected"]
    ]


if __name__ == "__main__":
    data = json.loads(GOLD.read_text(encoding="utf8"))
    if "--write" in sys.argv:
        for name, run in (("single", single), ("conversations", conversation)):
            for item in data[name]:
                item["expected"] = run(item)
        body = ",\n".join(
            f'"{name}": [\n' + ",\n".join(json.dumps(c, ensure_ascii=False) for c in data[name]) + "\n]"
            for name in ("single", "conversations")
        )
        GOLD.write_text(f'{{\n"note": {json.dumps(data["note"])},\n{body}\n}}\n', encoding="utf8", newline="\n")
    wrong = failures(data)
    for item, got in wrong:
        print(item, "\n   got", got)
    print(len(data["single"]) + len(data["conversations"]) - len(wrong), "passed,", len(wrong), "failed")
    sys.exit(bool(wrong))
