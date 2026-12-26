"""Validated, incremental public filing imports. Original NPZs are never rewritten."""

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from finrag.extract import borderless, chunks
from finrag.index import Encoder, build
from scripts.pages import CACHE, DATA, inspect, locate, original, sources

APPROVED = list(json.loads(Path(__file__).with_name("approved.json").read_text()))
STATUS = DATA / "ingestion"


def annual_records(pages, tokenizer):
    records, parents, warnings = [], {}, []
    for n, raw in enumerate(pages, 1):
        if not raw.strip():
            warnings.append(f"Page {n}: no searchable text")
            continue
        rows, parent, text = borderless(raw, n)
        if rows and all(len(tokenizer.encode(r["text"]).ids) <= 512 for r in rows):
            records.extend(rows)
            parents[rows[0]["parent"]] = parent
        else:
            text = raw
        numeric = sum(
            bool(re.search(r"\d[\d,.]*\)?\s+[$(\s]*\d[\d,.]*\)?\s*$", line)) for line in text.splitlines()
        )
        if numeric >= 2:
            warnings.append(f"Page {n}: {numeric} possible numeric lines kept as prose; inspect layout")
        for chunk in chunks(text, tokenizer):
            records.append(dict(kind="text", page=n, text=chunk))
    if not parents:
        raise ValueError("No annual tables detected")
    return records, parents, warnings


def ingest(key, encoder):
    inspect(key)
    doc = json.loads((CACHE / f"{key}.json").read_text())
    if not doc["identity_match"] or not (doc["period_end"] or "").endswith(key[-4:]):
        raise ValueError("Issuer or reporting period mismatch")
    if not any(len(borderless(doc["pages"][i - 1], i)[0]) >= 10 for i in doc["balance_pages"]):
        raise ValueError("Cannot verify balance sheet")
    path = locate(key)
    target = DATA / "library" / path.name
    idx = target.with_suffix(".npz")
    digest = doc["sha256"]
    if idx.exists():
        import numpy as np

        with np.load(idx, allow_pickle=False) as archive:
            if json.loads(str(archive["metadata"]))["sha256"] != digest:
                raise ValueError("Index conflict; preserve existing data")
        return "cached"
    for other in (DATA / "library").glob("*.pdf"):
        if other != target and hashlib.sha256(other.read_bytes()).hexdigest() == digest:
            raise ValueError("Duplicate PDF")
    if digest in {r["sha256"] for r in original.values()}:
        raise ValueError("Duplicate original")
    parsed = annual_records(doc["pages"], encoder.tokenizer)
    if path != target:
        if target.exists():
            raise ValueError("Destination exists")
        path.rename(target)
    result = build(target, idx, encoder, prepared=parsed, context=doc)
    return dict(records=len(result["rows"]), tables=len(result["parents"]), warnings=result["warnings"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    args = p.parse_args()
    STATUS.mkdir(exist_ok=True)
    encoder = Encoder()
    errors = []
    for key in APPROVED[args.part :: args.parts]:
        manifest = STATUS / (key + ".json")
        state = dict(
            company=sources[key][0],
            source_url=sources[key][1],
            started=datetime.now(timezone.utc).isoformat(),
        )
        try:
            result = ingest(key, encoder)
            if result == "cached" and manifest.exists():
                continue
            state.update(status="indexed", result=result)
        except Exception as exc:
            state.update(status="error", error=str(exc))
            errors.append(key)
        manifest.write_text(json.dumps(state, indent=2))
        print(key, state["status"], state.get("error", ""), flush=True)
    if errors:
        raise SystemExit("Review " + str(errors))
