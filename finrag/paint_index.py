"""Page-bound evidence and compact BGE representations."""

import re

import faiss
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .index import Encoder
from .paints import BASE, URLS, AnnualReport, digest, read, save
from .sectors import section


def chunks(key, pages):
    for i, p in enumerate(pages):
        text = p["text"]
        name, basis = section(key, i, text)
        table = name in ("Profit and loss", "Cash flows", "Balance sheet")
        if table:
            parts = [text]
        else:
            size = {
                "Risk": 1100,
                "Management discussion": 1450,
                "Notes and financial disclosures": 2100,
            }.get(name, 1700)
            parts = RecursiveCharacterTextSplitter(
                chunk_size=size,
                chunk_overlap=0,
                separators=["\n"] if basis != "report" else ["\n", ". ", " "],
            ).split_text(text)
        for part in parts:
            if part.strip():
                yield dict(
                    text=part, page=p["page"], side=p["side"], section=name, basis=basis
                )


def representation(row):
    # Compact retrieval key. The complete passage remains available to lexical search.
    words = re.findall(r"[a-zA-Z]{3,}", row["text"].lower())
    return (
        row["section"]
        + " "
        + " ".join(
            dict.fromkeys(
                w
                for w in words
                if w
                not in {
                    "and",
                    "the",
                    "for",
                    "from",
                    "with",
                    "are",
                    "this",
                    "that",
                    "was",
                    "has",
                    "have",
                    "which",
                    "company",
                }
            )
        )[:340]
    )


def build(key, model):
    loader = AnnualReport(key)
    data = read(BASE / "text" / f"{key}.json")
    if loader.meta != {k: data[k] for k in loader.meta}:
        raise ValueError(key)
    rows = list(chunks(key, data["pages"]))
    out = BASE / "indexes" / f"{key}.faiss"
    matrix = BASE / "embeddings" / f"{key}.npy"
    manifest = BASE / "chunks" / f"{key}.json"
    for f in (out, matrix):
        f.parent.mkdir(exist_ok=True, parents=True)
    keys = [representation(r) for r in rows]
    if (
        manifest.exists()
        and read(manifest)["rows"] == rows
        and out.exists()
        and matrix.exists()
        and digest(out) == read(manifest)["index"]
        and digest(matrix) == read(manifest).get("matrix")
    ):
        return
    order = sorted(range(len(rows)), key=lambda i: len(keys[i]))
    vectors = np.empty((len(rows), 384), dtype="float32")
    vectors[order] = model.encode([keys[j] for j in order])
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4)
    index = faiss.IndexFlatIP(384)
    index.add(vectors)
    np.save(matrix, vectors)
    faiss.write_index(index, str(out))
    save(
        manifest,
        dict(
            sha256=data["sha256"], index=digest(out), matrix=digest(matrix), rows=rows
        ),
    )
    print(key, len(rows), flush=True)


if __name__ == "__main__":
    model = Encoder()
    for k in sorted(URLS, key=lambda k: (-int(k[-4:]), k)):
        build(k, model)
