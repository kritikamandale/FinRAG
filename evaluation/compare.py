"""Local, paired narrative ablation. Scores evidence retrieval separately from detail coverage."""

import math
import os
import statistics
import time
from unittest.mock import patch

from evaluation.narrative import ask, norm, page_text
from finrag.paints import ROOT, read, save
from finrag.ranking import model


def score(row):
    top = list(dict.fromkeys(row["pages"]))[:3]
    rank = top.index(row["page"]) + 1 if row["page"] in top else 0
    return dict(
        recall3=int(bool(rank)),
        precision3=int(bool(rank)) / 3,
        mrr=1 / rank if rank else 0,
        ndcg3=1 / math.log2(rank + 1) if rank else 0,
        complete=int(row["matched"] == len(row["required"])),
        detail_recall=row["matched"] / len(row["required"]),
        quote_support=row["supported"] / max(len(row["pages"]), 1),
        latency_ms=row["ms"],
    )


def run():
    if model() is None:
        raise RuntimeError("Install the reranker before comparing modes.")
    directory = ROOT / "evaluation"
    cases = []
    for filename, year in [("gold", 2026), ("blind", 2025), ("final", 2024)]:
        for issuer, page, q, anchors in read(directory / f"narrative_{filename}.json"):
            key = f"{issuer}-{year}"
            page_content = page_text(key, page)
            assert all(norm(a) in page_content for a in anchors)
            cases.append((key, page, q, anchors))
    raw = []
    summary = {}
    modes = ["baseline", "fusion", "neural"]
    for mode in modes:
        with patch.dict(os.environ, FINRAG_RANKING=mode):
            ask("What risks were disclosed?", ["asian-2026"])
    for i, (key, page, q, anchors) in enumerate(cases):
        for mode in modes[i % 3 :] + modes[: i % 3]:
            with patch.dict(os.environ, FINRAG_RANKING=mode):
                start = time.perf_counter()
                response = ask(q, [key])
                ms = round((time.perf_counter() - start) * 1000, 2)
            hits = response["sources"]
            supported = sum(
                s["report"] == key
                and norm(s["text"]) in page_text(key, s["page"])
                and f"[{key} p. {s['page']}]" in response["answer"]
                for s in hits
            )
            matched = sum(
                any(
                    s["report"] == key
                    and s["page"] == page
                    and norm(a) in norm(s["text"])
                    and f"[{key} p. {page}]" in response["answer"]
                    for s in hits
                )
                for a in anchors
            )
            raw.append(
                dict(
                    mode=mode,
                    key=key,
                    question=q,
                    page=page,
                    required=anchors,
                    matched=matched,
                    supported=supported,
                    pages=[s["page"] for s in hits],
                    ms=ms,
                )
            )
    for mode in modes:
        values = [score(r) for r in raw if r["mode"] == mode]
        summary[mode] = {
            k: round(statistics.mean(x[k] for x in values), 5) for k in values[0]
        }
        summary[mode]["p95_ms"] = sorted(x["latency_ms"] for x in values)[
            math.ceil(0.95 * len(values)) - 1
        ]
    save(directory / "ranking_comparison.json", dict(summary=summary, cases=raw))
    print(summary)


if __name__ == "__main__":
    run()
