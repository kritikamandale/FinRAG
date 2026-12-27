"""Run against the real FastAPI SSE path with a temporary isolated test account."""

import json
import math
import statistics
import tempfile
import time
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from finrag import access, api
from finrag.paints import read, save


def grade(case, response, elapsed, failed):
    got = response.get("results", [])
    sources = response.get("sources", [])
    returned = list(dict.fromkeys((r["report"], r["page"]) for r in sources))
    expected = case.get("expected", [])
    if "phrase" in case:
        relevant = {(case["keys"][0], p) for p in case["pages"]}
        supported = [
            (r["report"], r["page"]) in relevant
            and case["phrase"] in " ".join(r["text"].lower().split())
            for r in sources
        ]
        passed = any(supported)
    else:
        relevant = {(r["key"], r["page"]) for r in expected}
        supported = [(r["report"], r["page"]) in relevant for r in sources]
        passed = len(got) == len(expected) and all(
            any(
                g["report"] == r["key"]
                and g["metric"] == r["metric"]
                and g["unit"] == r["unit"]
                and abs(Decimal(r["value"]) - Decimal(g["value"])) < Decimal(".0001")
                for g in got
            )
            for r in expected
        )
        if not expected:
            passed = not sources and response.get("answer", "").startswith(
                "Insufficient evidence"
            )
    checks = {
        "answer": int(passed and not failed),
        "failure": int(failed),
        "latency_ms": elapsed,
    }
    if expected:
        checks["numerical"] = int(passed and not failed)
    if relevant:
        top = returned[:3]
        hits = len(set(top) & relevant)
        checks["ndcg_at_3"] = sum(
            1 / math.log2(i + 2) for i, v in enumerate(top) if v in relevant
        ) / sum(1 / math.log2(i + 2) for i in range(min(3, len(relevant))))
        checks.update(
            precision_at_3=hits / 3,
            recall_at_3=hits / len(relevant),
            mrr=next((1 / i for i, v in enumerate(returned, 1) if v in relevant), 0),
            context_precision=sum(supported) / max(1, len(supported)),
            context_recall=len(set(returned) & relevant) / len(relevant),
            citation_correctness=sum(supported) / max(len(supported), 1),
            citation_completeness=int(
                bool(returned)
                and all(f"[{k} p. {p}]" in response["answer"] for k, p in returned)
                and (any(supported) if "phrase" in case else relevant <= set(returned))
            ),
        )
    else:
        checks["abstention"] = int(passed and not failed)
    if sources:
        checks["unsupported_proxy"] = 1 - sum(supported) / len(sources)
    return dict(
        id=case["id"],
        split=case["split"],
        question=", ".join(case["keys"]) + " · " + case["question"],
        category=case["category"],
        passed=bool(checks["answer"]),
        before=json.dumps(expected or case.get("pages", "Abstain")),
        answer=response.get("answer", "Request failure"),
        checks=checks,
    )


def run():
    out = []
    summary = {}
    with (
        tempfile.TemporaryDirectory() as folder,
        patch.object(access, "ACCOUNTS", Path(folder) / "accounts"),
        TestClient(api.app, headers={"X-Finrag": "1"}) as client,
    ):
        assert (
            client.post(
                "/api/session",
                json=dict(username="assessment", key=access.issue("assessment")),
            ).status_code
            == 200
        )
        for split in ["development", "heldout"]:
            metrics = defaultdict(list)
            for case in read(Path("evaluation") / (split + ".json")):
                start = time.perf_counter()
                res = client.post(
                    "/api/ask",
                    json=dict(
                        question=case["question"],
                        report=case["keys"][0],
                        compare=case["keys"][1:],
                    ),
                )
                elapsed = round((time.perf_counter() - start) * 1000, 2)
                failed = res.status_code != 200 or "event: answer" not in res.text
                body = {} if failed else json.loads(res.text.split("data: ")[-1])
                row = grade(case, body, elapsed, failed)
                out.append(row)
                for m, v in row["checks"].items():
                    metrics[m].append(v)
            summary[split] = {
                m: round(statistics.mean(v), 5) for m, v in metrics.items()
            }
            summary[split]["p95_ms"] = sorted(metrics["latency_ms"])[
                math.ceil(0.95 * len(metrics["latency_ms"])) - 1
            ]
            summary[split]["n"] = len(metrics["answer"])
    save(Path("evaluation/results.json"), out)
    save(Path("evaluation/summary.json"), summary)
    print(summary)
    print("Missed IDs", [r["id"] for r in out if not r["passed"]])


if __name__ == "__main__":
    run()
