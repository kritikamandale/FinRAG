"""Evaluate evidence completeness against independently read PDF pages."""

import argparse
import hashlib
import os
import re
import time
import unicodedata

import pypdfium2 as pdf
from dotenv import load_dotenv

from finrag.paints import ROOT, digest, read, save
from finrag.provider import ProviderError
from finrag.research import ask, source


def norm(t):
    # NFKC turns printed ligatures such as "ﬃ" into plain letters.
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKC", t).lower())


def page_text(key, page):
    with pdf.PdfDocument(source(key)) as doc:
        p = doc[page - 1]
        text = p.get_textpage()
        result = text.get_text_bounded()
        text.close()
        p.close()
        return norm(result)


SETS = {  # Question file, result prefix and fiscal year. Fresh sets name the report themselves.
    "gold": ("narrative_gold", "narrative", "-2026"),
    "blind": ("narrative_blind", "blind", "-2025"),
    "final": ("narrative_final", "final", "-2024"),
    "fresh": ("narrative_fresh", "fresh", ""),
    "fresh2": ("narrative_fresh2", "fresh2", ""),
    "fresh3": ("narrative_fresh3", "fresh3", ""),
    "fresh4": ("narrative_fresh4", "fresh4", ""),
}


def run(cloud=False, name="gold"):
    load_dotenv(ROOT / ".env")
    questions, prefix, year = SETS[name]
    gold = ROOT / "evaluation" / f"{questions}.json"
    cases = read(gold)
    mode = "gemini" if cloud else "local"
    path = ROOT / "evaluation" / f"{prefix}_{mode}.json"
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
        key = issuer + year
        reference = page_text(key, page) if page else ""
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
                passed=len(matched) == len(required) if page else not hits,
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
    cli.add_argument("--set", choices=SETS, default="gold", dest="name")
    args = cli.parse_args()
    run(args.gemini, args.name)
