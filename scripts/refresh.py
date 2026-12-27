"""Offline incremental artifact repair, read-only unless --apply is passed."""

import argparse

from finrag import ledger, paint_index, paints
from finrag.paints import BASE, ROOT, URLS, digest, read


def valid(path, expected):
    return path.exists() and digest(path) == expected


def changes():
    catalog = read(BASE / "catalog.json") if (BASE / "catalog.json").exists() else {}
    pins = read(ROOT / "scripts/pinned.json")
    filings = read(ROOT / "scripts/filings.json")
    updates = {}
    for key, url in URLS.items():
        src = BASE / "source" / f"{key}.pdf"
        if not valid(src, pins[key]) or read(src.with_suffix(".json"))["url"] != url:
            raise ValueError(f"Review pinned source for {key} before rebuilding")
        meta = catalog.get(key, {})
        text = BASE / "text" / f"{key}.json"
        tasks = []
        if (
            not text.exists()
            or read(text).get("sha256") != pins[key]
            or read(text).get("layout") != 2
        ):
            tasks.append("extract")
        elif meta.get("text_hash") and not valid(text, meta["text_hash"]):
            raise ValueError(f"Unverified text for {key}. Restore before rebuilding.")
        if (
            tasks
            or not valid(BASE / "facts" / f"{key}.json", meta.get("ledger_hash"))
            or any(meta.get(k) != v for k, v in filings[key].items())
        ):
            tasks.append("ledger")
        path = BASE / "chunks" / f"{key}.json"
        chunks = read(path) if path.exists() else {}
        if (
            "extract" in tasks
            or chunks.get("sha256") != pins[key]
            or not valid(BASE / "embeddings" / f"{key}.npy", chunks.get("matrix"))
            or not valid(BASE / "indexes" / f"{key}.faiss", chunks.get("index"))
        ):
            tasks.append("index")
        if tasks:
            updates[key] = tasks
    return updates


def run(apply=False):
    updates = changes()
    print("Pending", updates)
    if not apply:
        return
    model = None
    for key, tasks in updates.items():
        if "extract" in tasks:
            paints.extract(key)
        if "index" in tasks:
            if model is None:
                model = paint_index.Encoder()
            paint_index.build(key, model)
    keys = {key for key, tasks in updates.items() if "ledger" in tasks}
    if keys:
        ledger.build(only=keys)
    if changes():
        raise RuntimeError("Incomplete refresh")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    run(parser.parse_args().apply)
