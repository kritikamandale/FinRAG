"""Standalone audit. Never import this runner into the application."""

import argparse
import csv
import hashlib
import json
import os
import random
import re
import statistics
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from dotenv import load_dotenv

from finrag import finance
from finrag.provider import ProviderError
from finrag.retrievers import StatementRetriever
from scripts.evaluate import key, score

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "evaluation"
OUT = BASE / "retrieval-audit"
MODES = ("baseline", "dedup", "rerank", "top2", "exact", "scoped")


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def setup():
    cases = load(BASE / "questions.json")
    docs = {d: load(ROOT / f"data/metadata/{d}.json") for c in cases for d in c["reports"]}
    saved = {r["id"]: r for r in load(BASE / "langchain-gemini.json")}
    assert len(cases) == len(saved) == 50
    for c in cases:
        inputs = [docs[k] for k in c["reports"]]
        r = saved[c["id"]]
        assert (
            hashlib.sha256(json.dumps([c, r["model"], [d["facts"] for d in inputs]]).encode()).hexdigest()
            == r["fingerprint"]
        )
        assert len(set(map(key, c["expected_sources"]))) == len(c["expected_sources"])
        for g in c["expected_sources"]:
            rows = [
                r
                for r in docs[g["document_id"]]["facts"]
                if (r["page"], r["metric"], r["year"]) == key(g)[1:]
            ]
            assert len(rows) == 1 and all(rows[0][k] == g[k] for k in ("value", "currency", "unit"))
    return cases, docs, saved


def variant(mode):
    if mode == "baseline":
        return StatementRetriever

    class Trial(StatementRetriever):
        def _get_relevant_documents(self, query, *, run_manager):
            docs = super()._get_relevant_documents(query, run_manager=run_manager)
            if mode == "top2":
                return docs[:2]

            def identity(d):
                r = d.metadata
                return r["document_id"], r["metric"], r["year"]

            if mode == "dedup":
                seen = set()
                keep = []
                for d in docs:
                    r = d.metadata
                    signature = tuple(
                        r[k] for k in ("company", "year", "metric", "value", "currency", "unit")
                    )
                    if signature not in seen:
                        seen.add(signature)
                        keep.append(d)
                return keep
            if mode == "rerank":
                words = set(re.findall("[a-z]+", query.lower()))

                def order(d):
                    tokens = set(re.findall("[a-z]+", d.metadata["label"].lower()))
                    return (identity(d) not in self.needs, -len(tokens & words) / max(1, len(tokens | words)))

                return sorted(docs, key=order)
            if mode == "scoped":
                mentioned = {
                    v
                    for name, v in finance.COMPANIES.items()
                    if re.search(r"\b" + name + r"\b", query.lower().replace("-", " "))
                }
                if mentioned and mentioned != {doc.split("-")[0] for doc, _, _ in self.needs}:
                    return []
            return [d for d in docs if identity(d) in self.needs]

    return Trial


def run_case(c, docs, cloud=False):
    return finance.financial(c["question"], [docs[k] for k in c["reports"]], cloud)


def trace(c, r):
    return dict(
        id=c["id"],
        answer=r["answer"],
        claims=r["claims"],
        metrics=score(c, r),
        candidates=[[*key(x), x["value"]] for x in r["candidates"]],
    )


def live(cases, docs, saved):
    load_dotenv(ROOT / ".env")
    dest = OUT / "live.json"
    results = load(dest) if dest.exists() else []
    with patch.object(finance, "StatementRetriever", variant("scoped")):
        for c in cases:
            src = saved[c["id"]]
            assert src["model"] == os.getenv("GEMINI_MODEL")
            if any(r["id"] == c["id"] and r["fingerprint"] == src["fingerprint"] for r in results):
                continue
            for attempt in range(4):
                start = time.perf_counter()
                try:
                    result = run_case(c, docs, True)
                    break
                except ProviderError as exc:
                    print("provider", exc.code, flush=True)
                    if exc.code not in (0, 429, 500, 502, 503, 504) or attempt == 3:
                        raise
                    time.sleep(15 if exc.code == 429 else 3)
            item = trace(c, result)
            item.update(
                seconds=time.perf_counter() - start,
                model=src["model"],
                fingerprint=src["fingerprint"],
                called=bool(result["candidates"]),
                retries=attempt,
            )
            if not item["called"]:
                item["metrics"]["model"] = None
            results = [r for r in results if r["id"] != item["id"]] + [item]
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(json.dumps(results, indent=2))
            tmp.replace(dest)
            print(c["id"], item["metrics"]["correct"], flush=True)
            if item["called"]:
                time.sleep(2.5)


def summarize(rows):
    return {
        k: statistics.mean(v)
        if (v := [r["metrics"][k] for r in rows if r["metrics"][k] is not None])
        else None
        for k in rows[0]["metrics"]
    }


def label(r, gold):
    if not gold:
        return "unscored: unavailable"
    if key(r) in set(map(key, gold)):
        return "relevant"
    if any(
        all(r[k] == g[k] for k in ("metric", "year", "value", "currency", "unit"))
        and r["document_id"].split("-")[0] == g["document_id"].split("-")[0]
        for g in gold
    ):
        return "other filing repeats target"
    if any(g["document_id"] == r["document_id"] and g["metric"] == r["metric"] for g in gold):
        return "other fiscal column"
    return "other metric"


def offline(cases, docs, saved):
    stats = {}
    ledger = []
    timings = {m: [] for m in MODES}
    rng = random.Random(302)
    order = list(cases)
    for iteration in range(21):
        rng.shuffle(order)
        for mode in rng.sample(MODES, len(MODES)):
            with patch.object(finance, "StatementRetriever", variant(mode)):
                for c in order:
                    start = time.perf_counter_ns()
                    result = run_case(c, docs)
                    elapsed = (time.perf_counter_ns() - start) / 1e6
                    if iteration:
                        timings[mode].append(elapsed)
    for mode in MODES:
        rows = []
        counts = Counter()
        payload_bytes = 0
        with patch.object(finance, "StatementRetriever", variant(mode)):
            for c in cases:
                result = run_case(c, docs)
                t = trace(c, result)
                t["metrics"]["model"] = None
                rows.append(t)
                if mode == "baseline":
                    assert t["candidates"] == saved[c["id"]]["candidates"]
                hits = result["candidates"]
                if hits:
                    with patch.object(finance, "generate", return_value=[]) as capture:
                        finance.choose(c["question"], hits)
                    payload_bytes += len(json.dumps(capture.call_args.args[1]).encode("utf8"))
                gold = c["expected_sources"]
                assert len(hits) == len(set(map(key, hits)))
                for rank, r in enumerate(hits, 1):
                    outcome = label(r, gold)
                    counts[outcome] += 1
                    counts["outside"] += r["document_id"] not in c["reports"]
                    same = any((r["document_id"], r["page"]) == (g["document_id"], g["page"]) for g in gold)
                    counts["extra same page"] += same and outcome != "relevant"
                    if mode == "baseline":
                        ledger.append(
                            dict(
                                id=c["id"],
                                question=c["question"],
                                selected=" | ".join(c["reports"]),
                                rank=rank,
                                status=outcome,
                                same_gold_page=same,
                                **{
                                    k: r[k]
                                    for k in (
                                        "document_id",
                                        "page",
                                        "company",
                                        "fiscal_year",
                                        "metric",
                                        "year",
                                        "value",
                                        "currency",
                                        "unit",
                                        "parent",
                                        "row_index",
                                        "source_label",
                                    )
                                },
                            )
                        )
        (OUT / f"{mode}.json").write_text(json.dumps(rows, indent=2))
        times = timings[mode]
        stats[mode] = dict(
            metrics=summarize(rows),
            counts=dict(counts),
            payload_bytes=payload_bytes,
            total=sum(len(r["candidates"]) for r in rows),
            median_ms=statistics.median(times),
            p95_ms=statistics.quantiles(times, n=100)[94],
            mean_ms=statistics.mean(times),
        )
    with (OUT / "ranked-cells.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ledger[0])
        writer.writeheader()
        writer.writerows(ledger)
    (OUT / "summary.json").write_text(json.dumps(stats, indent=2))
    for mode, s in stats.items():
        print(
            mode,
            s["total"],
            s["counts"],
            round(s["median_ms"], 4),
            round(s["p95_ms"], 4),
            s["metrics"]["correct"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    (live if args.live else offline)(*setup())
