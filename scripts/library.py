"""Download or index the public PDFs listed in reports.json."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import argparse
import json
import hashlib
import time
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "data/library"
SOURCES = json.loads(Path(__file__).with_name("reports.json").read_text())


def download(key):
    title, url = SOURCES[key]
    target = LIB / f"{key}.pdf"
    if target.exists():
        return
    with urlopen(url, timeout=100) as response:
        buf = response.read(80_000_001)
    if not buf.startswith(b"%PDF-") or len(buf)>80_000_000:
        raise ValueError("Invalid PDF response")
    with pymupdf.open(stream=buf, filetype="pdf") as doc:
        sample = " ".join(p.get_text() for p in doc[:min(20,len(doc))]).lower()
        if len(doc)<40 or key[-4:] not in sample or title.lower() not in sample:
            raise ValueError(f"Verify source identity: {len(doc)} pages, {sample[:90]!r}")
        print(key,len(doc),"pages",flush=True)
    part = target.with_suffix(".part")
    part.write_bytes(buf)
    part.replace(target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--rebuild", action="store_true", help="Re-index even if the PDF is unchanged")
    parser.add_argument("keys",nargs="*")
    args = parser.parse_args()
    keys = args.keys or list(SOURCES)
    if not set(keys).issubset(SOURCES):
        parser.error("Choose a report ID from scripts/reports.json")
    failures = []
    LIB.mkdir(parents=True,exist_ok=True)
    if args.download:
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = {k:pool.submit(download,k) for k in keys}
            for k,f in jobs.items():
                if f.exception():
                    print(k,ascii(str(f.exception())),flush=True)
                    failures.append(k)
        if failures:
            raise SystemExit("Download failed for " + ", ".join(failures))
        return
    from finrag.index import Encoder, build
    import numpy as np
    encoder = Encoder()
    for key in keys:
        path = LIB / f"{key}.pdf"
        index = path.with_suffix(".npz")
        if not path.exists():
            print(key, "missing PDF",flush=True)
            failures.append(key)
            continue
        try:
            if index.exists() and not args.rebuild:
                with np.load(index, allow_pickle=False) as archive:
                    old = json.loads(str(archive["metadata"]))
                if old["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest():
                    continue
            start = time.monotonic()
            result = build(path,index,encoder)
            print(key,len(result['rows']),"records",len(result['parents']),"tables",round(time.monotonic()-start,1),"s",flush=True)
        except Exception as exc:
            print(key, "ERROR", repr(exc),flush=True)
            failures.append(key)
    if failures:
        raise SystemExit("Indexing failed for " + ", ".join(failures))


if __name__ == "__main__":
    main()
