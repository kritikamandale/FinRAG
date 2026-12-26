"""Verify stored traces and render both adaptive evaluation reports without network calls."""

import random
import statistics as stat
import time
from collections import Counter
from unittest.mock import patch

from finrag import finance
from finrag.retrievers import StatementRetriever
from scripts.retrieval_audit import BASE, OUT, load, run_case, setup, summarize, trace


def median(rows, k):
    return stat.median(r[k] for r in rows)


def usage(rows):
    calls = [c for r in rows for c in r["calls"]]
    tokens = [c["tokens"] for c in calls if c.get("tokens")]
    return (
        f"{sum(bool(r['calls']) for r in rows)} cases sent, {len(calls)} provider attempts, "
        f"{len(tokens)} responses with usage metadata, {sum(t['input_tokens'] for t in tokens):,} input and "
        f"{sum(t['output_tokens'] for t in tokens):,} output tokens. "
        f"Median duration across all cases including abstentions was {median(rows, 'elapsed_ms'):.1f} ms. "
        "Timers include retries and backoff but exclude pacing between cases. Failed requests may lack usage metadata."
    )


def financial_report():
    cases, docs, saved = setup()
    local = load(BASE / "adaptive-local.json")
    live = load(BASE / "adaptive-live.json")
    base = load(OUT / "summary.json")["baseline"]
    retrieval = []
    latency = []

    class Timed(StatementRetriever):
        def _get_relevant_documents(self, query, *, run_manager):
            t = time.perf_counter()
            result = super()._get_relevant_documents(query, run_manager=run_manager)
            retrieval.append((time.perf_counter() - t) * 1000)
            return result

    rng = random.Random(302)
    order = list(cases)
    with patch.object(finance, "StatementRetriever", Timed):
        for i in range(21):
            rng.shuffle(order)
            if i == 1:
                retrieval.clear()
            for c in order:
                start = time.perf_counter()
                result = run_case(c, docs)
                if i:
                    latency.append((time.perf_counter() - start) * 1000)
                if i == 0:
                    assert trace(c, result)["candidates"] == local[c["id"] - 1]["candidates"]
    for case, a, b in zip(cases, local, live, strict=True):
        assert case["id"] == a["id"] == b["id"]
        assert a["source_fingerprint"] == b["source_fingerprint"] == saved[b["id"]]["fingerprint"]
        assert a["candidates"] == b["candidates"]
        with patch.object(finance, "choose", return_value=b["claims"]):
            replay = trace(case, run_case(case, docs, True))
        if not b["calls"]:
            replay["metrics"]["model"] = None
        assert replay["answer"] == b["answer"] and replay["metrics"] == b["metrics"]
    metrics = [summarize(list(saved.values())), summarize(local), summarize(live)]
    lines = [
        "# Adaptive financial benchmark",
        "",
        "The 50 [existing questions](questions.json) use selected reports. The historical [LangChain run](langchain-gemini.json), [adaptive local results](adaptive-local.json) and [fresh adaptive provider run](adaptive-live.json) share the original case and fact references. Model name and original fingerprints were checked. The current code replayed the live selections and matched the saved answers and scores.",
        "",
        "Metric | Saved baseline | Adaptive local | Adaptive cloud",
        "---|---:|---:|---:",
    ]
    for k in (
        "precision",
        "recall",
        "mrr",
        "docs",
        "correct",
        "numeric",
        "calculation",
        "citation",
        "completeness",
        "unsupported",
        "unavailable",
        "cross",
        "units",
    ):
        fmt = ".3f" if k == "mrr" else ".1%"
        lines.append(k + " | " + " | ".join(format(m[k], fmt) for m in metrics))
    lines += [
        "",
        "Recall and precision use the original evaluator on the 45 answerable cases. Each cell key includes the filing, page, metric and fiscal column. The first five positions have 70 possible distinct positives out of 225. Precision@5 cannot exceed 31.1% on unique cells. MRR measures the first match. The same 20 questions have one target and 25 have two. Unavailable cases count toward correctness and abstention only for answer assessment. See [original definitions](RAG_EVALUATION_REPORT.md). Unsupported rate measures unsupported financial inputs, not general factuality.",
        "",
        "Context | Baseline | Adaptive",
        "---|---:|---:",
    ]

    def context(rows):
        parts = []
        for c, r in zip(cases, rows, strict=True):
            if c["expected_sources"]:
                target = {
                    tuple(g[k] for k in ("document_id", "page", "metric", "year", "value"))
                    for g in c["expected_sources"]
                }
                actual = set(map(tuple, r["candidates"]))
                parts.append(
                    (
                        len(actual & target) / max(1, len(actual)),
                        len(actual & target) / len(target),
                        target <= actual,
                    )
                )
        return [stat.mean(v) for v in zip(*parts)]

    for name, a, b in zip(
        ["Precision@Returned", "Evidence coverage", "Complete input sets"],
        context([saved[c["id"]] for c in cases]),
        context(live),
    ):
        lines.append(f"{name} | {a:.1%} | {b:.1%}")
    payload = sum(r["calls"][-1]["bytes"] for r in live if r["calls"])
    lines.extend(
        [
            f"Cells across 50 questions | {base['total']} | {sum(len(r['candidates']) for r in live)}",
            f"Question plus cells JSON bytes | {base['payload_bytes']:,} | {payload:,}",
            f"Median local ms | {base['median_ms']:.3f} | {stat.median(latency):.3f}",
            f"p95 local ms | {base['p95_ms']:.3f} | {stat.quantiles(latency, n=100)[94]:.3f}",
            "",
            f"JSON fell by {1 - payload / base['payload_bytes']:.1%} excluding prompt and schema. The historical baseline sent all 50 questions. The adaptive run skipped empty contexts. "
            + usage(live),
            "",
            f"Local timing repeats the previous audit design with preloaded sidecars, one warmup and 20 shuffled passes. The current median retrieval body took {stat.median(retrieval):.3f} ms excluding LangChain invocation and planning on requests reaching retrieval. The full local median changed by {stat.median(latency) - base['median_ms']:+.3f} ms. Historical runs were measured separately. Host load varies. Historical cloud latency and tokens are unavailable, so no cloud speed or cost improvement is claimed.",
            "",
            "The baseline used a curated selection with known reports. This suite does not validate generalization, arbitrary financial queries, or narrative reasoning. The eight formulas also have separate unit and regression tests.",
            "",
        ]
    )
    (BASE / "ADAPTIVE_RETRIEVAL_BENCHMARK.md").write_text("\n".join(lines), encoding="utf8")


def narrative_report():
    cases = load(BASE / "narrative-questions.json")
    modes = ["dense", "keyword", "hybrid", "adaptive", "live"]
    runs = [load(BASE / f"narrative-{m}.json") for m in modes]
    assert all([r["id"] for r in run] == list(range(1, 31)) for run in runs)
    assert all(a["ranks"] == b["ranks"] and a["context"] == b["context"] for a, b in zip(*runs[-2:]))
    lines = [
        "# Narrative retrieval evaluation",
        "",
        "The [30 cases](narrative-questions.json) cover four issuers. They contain 27 answerable requests with 30 manually selected passages, including three two-section questions. Three negative probes name fictional projects or products. Their phrases were checked for absence in the selected reports. Each positive excerpt was verified in the physical PDF and indexed text. Alternative chunk IDs for overlap count as one target.",
        "",
        "The cases informed clause handling and ranking changes. This is a development regression set. Reference excerpts are intentionally narrow and do not cover every valid paraphrase or alternate page.",
        "",
        "Mode | P@5 | R@5 | MRR | Full retrieval | P@returned | Coverage | Correct | Citation | Cite coverage | Unsupported | Abstention",
        "---|" + "---:|" * 11,
    ]
    for mode, rows in zip(modes, runs):
        m = summarize(rows)
        lines.append(
            mode
            + " | "
            + " | ".join(
                format(m[k], ".3f" if k == "mrr" else ".1%")
                for k in (
                    "precision",
                    "recall",
                    "mrr",
                    "complete",
                    "context_precision",
                    "coverage",
                    "correct",
                    "citation",
                    "completeness",
                    "unsupported",
                    "unavailable",
                )
            )
        )
    lines.extend(
        [
            "",
            "Dense uses raw FAISS. Keyword uses the sentence index alone. Hybrid is the preserved pre-adaptive ReportRetriever plus local reader forced down the narrative path. All three use the original local reader. Adaptive uses the new ranker and local extracts. Live uses the same adaptive passages with Gemini ID and page selection. The original hybrid row is a controlled narrative component baseline, not a prior end-to-end cloud run.",
            "",
            "Retrieval credits unique gold passage groups by ID, page and normalized excerpt. Precision divides by five. Recall divides by required groups. Full retrieval requires every group. MRR uses the first matching rank. Precision at returned depth measures the fraction of offered text records containing an annotated excerpt. Coverage measures the fraction of required passages surviving context selection. These retrieval measures exclude the three negative probes.",
            "",
            "Answer correctness requires every annotated excerpt on a line citing the required page and no extra cited pages, or an explicit abstention on a negative probe. Citation precision measures credited pages among emitted pages. Completeness measures credited pages among required pages. Unsupported is a text-containment proxy on emitted lines and may reject reformatted table answers. It does not prove entailment. Numerical accuracy is not applicable to the narrative set. Percentages macro-average applicable cases.",
            "",
            "Mode | Median retrieval ms | Median response ms | Context items | Text characters | Serialized text bytes",
            "---|---:|---:|---:|---:|---:",
        ]
    )
    for mode, rows in zip(modes, runs):
        lines.append(
            f"{mode} | {median(rows, 'retrieval_ms'):.2f} | {median(rows, 'elapsed_ms'):.2f} | {sum(len(r['context']) for r in rows)} | {sum(r['chars'] for r in rows):,} | {sum(r['json_bytes'] for r in rows):,}"
        )
    live = runs[-1]
    lines.extend(
        [
            "",
            "All modes use preloaded report objects. Adaptive response time is a separate LCEL invocation after inspecting the rankings. The lexical cache can be warm. Baselines time ranking and reading directly. Text bytes exclude model instructions and record metadata. "
            + usage(live),
            "",
            "Category | Cases | Hybrid local correct | Adaptive local correct | Adaptive cloud correct",
            "---|---:|---:|---:|---:",
        ]
    )
    for cat, n in Counter(c["category"] for c in cases).items():
        lines.append(
            f"{cat} | {n} | "
            + " | ".join(
                str(sum(r["metrics"]["correct"] for r in run if r["category"] == cat)) for run in runs[2:]
            )
        )
    lines.extend(["", "## Exceptions", ""])
    for mode, rows in zip(modes[-2:], runs[-2:]):
        lines.append(
            f"{mode} failed case IDs · " + str([r["id"] for r in rows if not r["metrics"]["correct"]])
        )
    lines += [
        "",
        "Case 16 references Amazon FY2024 page 33. Page 38 gives a less specific hiring and infrastructure explanation. The strict reference scorer does not award credit for that alternate passage. The initial prefix-copy pilot was stopped after five cases because exact opening-word validation led to refusals. The separate final run checks ID and page and renders original evidence only. No pilot responses are included in the final scores.",
        "",
        "Inspect [hybrid](narrative-hybrid.json), [local](narrative-adaptive.json) and [live](narrative-live.json) traces for answer text, retrieved IDs, selected passages and timings. Independent annotation and unseen reports are needed before making broader claims.",
        "",
    ]
    (BASE / "NARRATIVE_RETRIEVAL_EVALUATION.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    financial_report()
    narrative_report()
