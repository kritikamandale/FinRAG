"""Evaluate evidence completeness against independently read PDF pages."""

import argparse
import hashlib
import os
import re
import time

import pypdfium2 as pdf
from dotenv import load_dotenv

from finrag.paints import ROOT, digest, read, save
from finrag.provider import ProviderError
from finrag.research import ask, source


def norm(t):
    return re.sub("[^a-z0-9]", "", t.lower())


def page_text(key, page):
    with pdf.PdfDocument(source(key)) as doc:
        p = doc[page - 1]
        text = p.get_textpage()
        result = text.get_text_bounded()
        text.close()
        p.close()
        return norm(result)


def run(cloud=False, blind=False, final=False):
    load_dotenv(ROOT / ".env")
    gold = (
        ROOT
        / "evaluation"
        / (
            "narrative_final.json"
            if final
            else "narrative_blind.json"
            if blind
            else "narrative_gold.json"
        )
    )
    cases = read(gold)
    mode = "gemini" if cloud else "local"
    path = (
        ROOT
        / "evaluation"
        / (
            f"final_{mode}.json"
            if final
            else f"blind_{mode}.json"
            if blind
            else f"narrative_{mode}.json"
        )
    )
    results = []
    fingerprint = hashlib.sha256(
        (
            digest(gold)
            + digest(ROOT / "finrag/research.py")
            + digest(ROOT / "finrag/provider.py")
        ).encode()
    ).hexdigest()
    cache = read(path) if path.exists() and cloud else []
    for issuer, page, q, required in cases:
        key = issuer + ("-2024" if final else "-2025" if blind else "-2026")
        reference = page_text(key, page)
        assert all(norm(c) in reference for c in required), (
            key,
            page,
            [c for c in required if norm(c) not in reference],
        )
        prior = next(
            (
                r
                for r in cache
                if r["question"] == q
                and r["fingerprint"] == fingerprint
                and "error" not in r
                and r["model"] == os.getenv("GEMINI_MODEL")
            ),
            None,
        )
        if prior:
            results.append(prior)
            continue
        start = time.perf_counter()
        row = dict(
            key=key,
            question=q,
            page=page,
            model=os.getenv("GEMINI_MODEL") if cloud else "local",
            fingerprint=fingerprint,
        )
        try:
            a = ask(q, [key], cloud)
            hits = a["sources"]
            support = [
                s
                for s in hits
                if s["report"] == key
                and s["page"] == page
                and f"[{key} p. {page}]" in a["answer"]
            ]
            matched = [
                c for c in required if any(norm(c) in norm(s["text"]) for s in support)
            ]
            row.update(
                pages=[s["page"] for s in hits],
                matched=matched,
                required=required,
                passed=len(matched) == len(required),
                abstained=not hits,
                quotes=[s["text"] for s in hits] if cloud else [],
            )
        except ProviderError as exc:
            row.update(error=exc.code, passed=False)
        row.update(seconds=round(time.perf_counter() - start, 2))
        results.append(row)
        save(path, results)
        print(key, page, row["passed"], row.get("pages"), row.get("error"), flush=True)
        if cloud and (
            row.get("error") in (400, 401, 403, 404, 429) or row.get("error") == 0
        ):
            break
        if cloud:
            time.sleep(3)
    print(mode, len(results), sum(r["passed"] for r in results))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--gemini", action="store_true")
    cli.add_argument("--blind", action="store_true")
    cli.add_argument("--final", action="store_true")
    args = cli.parse_args()
    run(args.gemini, args.blind, args.final)
