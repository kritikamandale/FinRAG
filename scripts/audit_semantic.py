"""Diagnostic only. Map retrieved table rows to structured facts without labels."""

import csv
import hashlib
import json
import re
import statistics
import time
from collections import Counter, defaultdict
from itertools import zip_longest

import numpy as np
from langsmith import tracing_context

from finrag.api import lookup, report
from finrag.retrievers import ReportRetriever
from scripts.retrieval_audit import OUT, key, label, setup


def fingerprint(s):
    return " ".join(s.lower().split())


def main():
    cases, docs, _ = setup()
    OUT.mkdir(exist_ok=True)
    reports = {k: report(lookup("berkshire" if k == "berkshire-2024" else k)[2]) for k in docs}
    matches = defaultdict(list)
    duplicates = Counter()
    for k, rep in reports.items():
        rows = rep.meta["rows"]
        for mode, fields in (
            ("same page", lambda r: (r["page"], r["text"])),
            ("same filing", lambda r: fingerprint(r["text"])),
        ):
            duplicates[mode] += len(rows) - len(set(map(fields, rows)))
        for f in docs[k]["facts"]:
            matches[k, f["page"], fingerprint(f["source_label"]), f["header"], f["raw"]].append(
                dict(f, document_id=k)
            )

    def search(k, q, mode):
        rep = reports[k]
        if mode == "dense":
            v = np.array([rep.encoder.embed_query(q)], dtype="float32")
            _, ids = rep.index.search(v, 5)
            return [(k, dict(rep.meta["rows"][n], id=f"E{n + 1}")) for n in ids[0] if n >= 0]
        return [(k, dict(d.metadata, text=d.page_content)) for d in ReportRetriever(report=rep).invoke(q)]

    def retrieve(c, mode):
        groups = [search(k, c["question"], mode) for k in c["reports"]]
        return [r for group in zip_longest(*groups) for r in group if r][:5]

    times = defaultdict(list)
    ledger = []
    stats = {}
    with tracing_context(enabled=False):
        for rep in range(4):
            for c in cases:
                for mode in ["dense", "hybrid"] if rep % 2 else ["hybrid", "dense"]:
                    start = time.perf_counter_ns()
                    hits = retrieve(c, mode)
                    if rep:
                        times[mode].append((time.perf_counter_ns() - start) / 1e6)
                        continue
                    for rank, (k, r) in enumerate(hits, 1):
                        mapped = []
                        for h, v in r.get("values", {}).items():
                            mapped.extend(matches[k, r["page"], fingerprint(r["label"]), h, v])
                        links = [key(f) for f in mapped if label(f, c["expected_sources"]) == "relevant"]
                        ledger.append(
                            dict(
                                id=c["id"],
                                mode=mode,
                                rank=rank,
                                report=k,
                                page=r["page"],
                                record=r["id"],
                                kind=r["kind"],
                                status="unscored"
                                if not c["expected_sources"]
                                else "linked"
                                if links
                                else "no exact link",
                                evidence=r.get("label") or re.sub(r"\s+", " ", r["text"])[:110],
                                targets=links,
                                digest=hashlib.sha256(fingerprint(r["text"]).encode()).hexdigest(),
                            )
                        )
    for mode in times:
        rows = [r for r in ledger if r["mode"] == mode]
        relevant = [r for r in rows if r["status"] == "linked"]
        solved = 0
        recalled = 0
        macro = []
        for c in cases:
            if not c["expected_sources"]:
                continue
            found = {t for r in relevant if r["id"] == c["id"] for t in r["targets"]}
            solved += len(found) == len(c["expected_sources"])
            recalled += len(found)
            macro.append(len(found) / len(c["expected_sources"]))
        stats[mode] = dict(
            linked_rows=len(relevant),
            targets=recalled,
            complete=solved,
            macro_target_recall=statistics.mean(macro),
            within_query_repeats=len(rows) - len({(r["id"], r["digest"]) for r in rows}),
            median_ms=statistics.median(times[mode]),
            p95_ms=statistics.quantiles(times[mode], n=100)[94],
        )
    stats["indexed_duplicate_excess"] = dict(duplicates)
    print(stats)
    (OUT / "semantic.json").write_text(json.dumps(stats, indent=2))
    with (OUT / "semantic-chunks.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ledger[0])
        w.writeheader()
        w.writerows(ledger)


if __name__ == "__main__":
    main()
