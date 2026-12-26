"""Run sealed narrative labels against original and adaptive retrievers."""

import argparse
import json
import re
import statistics
import time
from collections import Counter

import numpy as np
from dotenv import load_dotenv
from langsmith import tracing_context

from finrag import api
from finrag.answers import MISSING, local
from finrag.rag_chain import ask_reports
from finrag.retrievers import ReportRetriever
from scripts.adaptive_eval import save, timed
from scripts.retrieval_audit import BASE, load


def norm(s):
    return " ".join(s.lower().split())


def score(c, hits, context, answer):
    gold = c["evidence"]

    def links(r):
        return {
            i
            for i, g in enumerate(gold)
            if r["page"] == g["page"] and r["id"] in g["ids"] and norm(g["excerpt"]) in norm(r["text"])
        }

    ranked = [links(h) for h in hits[:5]]
    found = set().union(*ranked)
    ranks = [i for i, t in enumerate(ranked, 1) if t]
    offered = set().union(*(links(h) for h in context))
    expected = {g["page"] for g in gold}
    pages = set(map(int, re.findall(r"\[PDF p\. (\d+)\]", answer)))
    answered = bool(pages) and not answer.startswith(MISSING)
    lines = [line for line in answer.splitlines() if "[PDF p." in line]

    def linked(g):
        return any(f"[PDF p. {g['page']}]" in line and norm(g["excerpt"]) in norm(line) for line in lines)

    supported = {g["page"] for g in gold if linked(g)}
    unsupported = []
    for line in lines:
        p = int(re.search(r"\[PDF p\. (\d+)\]", line)[1])
        s = norm(line.split("]: ", 1)[-1])
        unsupported.append(not any(r["page"] == p and s in norm(r["text"]) for r in context))
    abstain = answer.startswith(MISSING) and not pages
    return dict(
        precision=len(found) / 5 if gold else None,
        recall=len(found) / len(gold) if gold else None,
        mrr=(1 / ranks[0] if ranks else 0) if gold else None,
        complete=found == set(range(len(gold))) if gold else None,
        context_precision=sum(bool(links(h)) for h in context) / len(context) if context and gold else None,
        coverage=len(offered) / len(gold) if gold else None,
        correct=(answered and all(linked(g) for g in gold) and pages == expected) if gold else abstain,
        citation=len(pages & supported) / len(pages) if pages else None,
        completeness=len(supported) / len(expected) if gold else None,
        unsupported=statistics.mean(unsupported) if unsupported else None,
        unavailable=abstain if not gold else None,
    )


def run(c, mode, live):
    key = c["report"]
    title, path, idx = api.lookup(key)
    rep = api.report(idx)
    q = c["question"]
    start = time.perf_counter()
    if mode == "dense":
        vec = np.asarray([rep.encoder.embed_query(q)], dtype="float32")
        _, ids = rep.index.search(vec, 5)
        hits = [dict(rep.meta["rows"][i], id=f"E{i + 1}") for i in ids[0]]
    elif mode == "keyword":
        hits, _ = rep.passages.retrieve(q, 5, "keyword")
    else:
        with tracing_context(enabled=False):
            docs = ReportRetriever(report=rep, adaptive=mode == "adaptive").invoke(q)
        hits = [dict(d.metadata, text=d.page_content) for d in docs]
    elapsed = (time.perf_counter() - start) * 1000
    if mode == "adaptive":
        response, clock = timed(lambda: ask_reports(q, [(key, title, path, rep)], live), live)
        answer = response["answer"]
        context = [dict(r, id=r["record_id"].split(":")[-1]) for r in response["sources"]]
    else:
        answer = local(q, hits)
        clock = dict(elapsed_ms=(time.perf_counter() - start) * 1000, calls=[])
        context = hits
    return dict(
        id=c["id"],
        mode=mode,
        answer=answer,
        category=c["category"],
        retrieval_ms=elapsed,
        **clock,
        ranks=[(r["id"], r["page"]) for r in hits],
        context=[(r["id"], r["page"]) for r in context],
        chars=sum(len(h["text"]) for h in context),
        json_bytes=len(json.dumps([r["text"] for r in context]).encode()),
        metrics=score(c, hits, context, answer),
    )


if __name__ == "__main__":
    load_dotenv(".env")
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    cases = load(BASE / "narrative-questions.json")
    for mode in ["adaptive"] if args.live else ["dense", "keyword", "hybrid", "adaptive"]:
        dest = BASE / f"narrative-{'live' if args.live else mode}.json"
        rows = load(dest) if args.resume and dest.exists() else []
        for c in cases:
            if not any(r["id"] == c["id"] for r in rows):
                r = run(c, mode, args.live)
                rows.append(r)
                save(dest, rows)
                if args.live and r["calls"]:
                    time.sleep(2.5)
        print(
            mode,
            Counter("pass" if r["metrics"]["correct"] else "fail" for r in rows),
            "missed retrieval",
            [r["id"] for r in rows if r["metrics"]["complete"] is False],
            "missed answers",
            [r["id"] for r in rows if not r["metrics"]["correct"]],
        )
