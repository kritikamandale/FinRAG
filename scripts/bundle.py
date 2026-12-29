"""Build dist/finrag, a self-contained folder for Hugging Face Spaces or Railway.

It holds only what the running app reads: code, page, model and evidence. By default a
report PDF is fetched from its official link when someone opens it. --pdfs adds smaller
copies of all 35 instead. Accounts, .env files and build tools are never included.
"""

import argparse
import gzip
import json
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from finrag.paints import BASE, ROOT, URLS, digest, read
from scripts import refresh

OUT = ROOT / "dist" / "finrag"
CACHE = ROOT / "dist" / "pdf-cache"
DPI, QUALITY = 96, 50
RECIPE = f"web-3-{DPI}-{QUALITY}"  # Change when shrink() changes, so cached copies are rebuilt.
CODE = (
    "__init__ __main__ access api conversation disclosures encoder glossary intent ledger "
    "filings paints provider ranking ratios research sectors telemetry"
).split()


def discard(pdf):
    """Drop design-tool leftovers that no PDF viewer shows."""
    for xref in range(1, pdf.xref_length()):
        try:
            names = pdf.xref_get_keys(xref)
        except Exception:
            continue  # The filing has a few broken, unused objects.
        for name in {"Metadata", "PieceInfo", "Thumb"} & set(names):
            pdf.xref_set_key(xref, name, "null")


def resample(pdf):
    """Shrink oversized photographs in place.

    Only image data changes. Page content, fonts and vector charts are left alone, because
    rewriting them (as pymupdf's rewrite_images does) can drop chart labels.
    """
    import io
    import math
    import zlib

    import pymupdf
    from PIL import Image

    needed = {}
    for page in pdf:
        for info in page.get_image_info(xrefs=True):
            a, b, c, d, *_ = info["transform"]
            points = math.hypot(a, b), math.hypot(c, d)
            old = needed.get(info["xref"], (0, 0))
            needed[info["xref"]] = max(points[0], old[0]), max(points[1], old[1])
    for xref, points in needed.items():
        if not xref or min(points) < 1:
            continue
        filters = pdf.xref_get_key(xref, "Filter")[1].replace(" ", "")
        raw = pdf.xref_stream_raw(xref)
        if filters in ("/DCTDecode", "[/DCTDecode]", "[/FlateDecode/DCTDecode]"):
            data = zlib.decompress(raw) if "Flate" in filters else raw
            image = Image.open(io.BytesIO(data))
            if image.mode not in ("L", "RGB", "CMYK"):
                continue
        elif filters in ("/JPXDecode", "[/JPXDecode]") and len(raw) > 20000:
            # JPEG 2000 may define its own colours, so convert to plain RGB.
            pixels = pymupdf.Pixmap(pdf, xref)
            if pixels.alpha or pdf.xref_get_key(xref, "SMaskInData")[1] not in ("null", "0"):
                continue
            pixels = pymupdf.Pixmap(pymupdf.csRGB, pixels)
            image = Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples)
        else:
            continue
        scale = max(points[0] / 72 * DPI / image.width, points[1] / 72 * DPI / image.height)
        if scale < 0.87:
            box = max(1, round(image.width * scale)), max(1, round(image.height * scale))
            image = image.resize(box, Image.Resampling.LANCZOS)
        out = io.BytesIO()
        image.save(out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        small = out.getvalue()
        if len(small) > 0.9 * len(raw):
            continue
        pdf.update_stream(xref, small, compress=False)
        for name, value in dict(
            Filter="/DCTDecode", DecodeParms="null", Width=str(image.width), Height=str(image.height)
        ).items():
            pdf.xref_set_key(xref, name, value)
        if "JPX" in filters:
            pdf.xref_set_key(xref, "ColorSpace", "/DeviceRGB")
            pdf.xref_set_key(xref, "BitsPerComponent", "8")
            pdf.xref_set_key(xref, "Decode", "null")


def shrink(key):
    """Every word and its position must stay the same, or the build stops."""
    import pymupdf

    pymupdf.TOOLS.mupdf_display_errors(False)
    source = BASE / "source" / f"{key}.pdf"
    target = CACHE / f"{key}-{RECIPE}-{digest(source)[:16]}.pdf"
    if not target.exists():
        temp = target.with_suffix(".part")
        with pymupdf.open(source) as pdf:
            before = [page.get_text("words") for page in pdf]
            resample(pdf)
            discard(pdf)
            pdf.save(temp, garbage=4, deflate=True, use_objstms=1, compression_effort=100)
        with pymupdf.open(temp) as pdf:
            if before != [page.get_text("words") for page in pdf]:
                raise ValueError(f"Text changed while shrinking {key}")
        if temp.stat().st_size >= source.stat().st_size:
            shutil.copyfile(source, temp)
        temp.replace(target)
    return key, target


def copy_pdfs(keys):
    CACHE.mkdir(parents=True, exist_ok=True)
    copies = {}
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        for job in as_completed([pool.submit(shrink, key) for key in keys]):
            key, path = job.result()
            target = OUT / "data/paints/source" / f"{key}.pdf"
            shutil.copyfile(path, target)
            copies[key] = dict(sha256=digest(target), original=digest(BASE / "source" / f"{key}.pdf"))
            print(key, round(target.stat().st_size / 1e6, 1), "MB", flush=True)
    (OUT / "data/paints/source/web_copies.json").write_text(json.dumps(copies, indent=1, sort_keys=True))


def pack(name, keys):
    folder = OUT / "data/paints" / name
    folder.mkdir(parents=True)
    for key in keys:
        # mtime=0 keeps rebuilt bundles identical when the evidence is unchanged.
        raw = (BASE / name / f"{key}.json").read_bytes()
        (folder / f"{key}.json.gz").write_bytes(gzip.compress(raw, 9, mtime=0))


def page():
    web = ROOT / "frontend"
    # next build rewrites these tracked files.
    kept = {web / n: (web / n).read_bytes() for n in ("tsconfig.json", "next-env.d.ts")}
    try:
        subprocess.run(
            [shutil.which("npm"), "run", "build"],
            cwd=web,
            env=dict(os.environ, FINRAG_STATIC_EXPORT="1", NEXT_TELEMETRY_DISABLED="1"),
            check=True,
        )
    finally:
        for path, content in kept.items():
            path.write_bytes(content)
    shutil.copytree(web / ".next-static", OUT / "ui")


def size(path):
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6


def main(reranker=False, pdfs=False):
    if refresh.changes():
        raise SystemExit("Evidence is out of date. Run python -m scripts.refresh --apply first.")
    shutil.rmtree(OUT, ignore_errors=True)
    keys = sorted(URLS)
    (OUT / "data/paints/source").mkdir(parents=True)
    if pdfs:
        copy_pdfs(keys)
    else:
        (OUT / "data/paints/source/on_demand").write_text("PDFs are fetched from scripts/paints.json links.\n")
    for name in ("chunks", "facts", "text"):
        pack(name, keys)
    (OUT / "data/paints/embeddings").mkdir()
    for key in keys:
        shutil.copyfile(BASE / "embeddings" / f"{key}.npy", OUT / "data/paints/embeddings" / f"{key}.npy")
    shutil.copyfile(BASE / "catalog.json", OUT / "data/paints/catalog.json")

    files = [f"finrag/{name}.py" for name in CODE]
    files += ["scripts/download_reranker.py", "scripts/paints.json", "scripts/pinned.json"]
    files += ["evaluation/results.json", "models/model_quantized.onnx", "models/tokenizer.json"]
    if reranker:
        files += ["models/reranker/model_quantized.onnx", "models/reranker/tokenizer.json"]
    for name in files:
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, OUT / name)
    for path in (ROOT / "deploy").iterdir():
        shutil.copyfile(path, OUT / path.name)
    page()

    names = [p.relative_to(OUT).as_posix() for p in OUT.rglob("*")]
    if any("accounts" in n or n.split("/")[-1].startswith(".env") for n in names):
        raise SystemExit("Private files found in the bundle.")
    if read(OUT / "data/paints/chunks" / f"{keys[0]}.json") != read(BASE / "chunks" / f"{keys[0]}.json"):
        raise SystemExit("Packed evidence differs from the original.")
    for part in sorted(OUT.iterdir()):
        if part.is_dir():
            print(f"{part.name:<12}{size(part):8.1f} MB")
    print(f"{'total':<12}{size(OUT):8.1f} MB in {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reranker", action="store_true", help="add the optional neural reranker (24 MB)")
    parser.add_argument("--pdfs", action="store_true", help="carry smaller copies of the 35 PDFs (286 MB)")
    args = parser.parse_args()
    main(args.reranker, args.pdfs)
