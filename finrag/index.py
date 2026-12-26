"""Local BGE embeddings and FAISS search with a single atomic snapshot."""

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

import faiss
import numpy as np
import onnxruntime as ort
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from tokenizers import Tokenizer

from .answers import YEAR, words
from .extract import extract
from .narrative import PassageIndex
from .statements import enrich

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models"
PREFIX = "Represent this sentence for searching relevant passages: "


def document(row, source, context=None, pages=None):
    metadata = {k: v for k, v in row.items() if k != "text"}
    if "document_id" not in metadata:
        context = context or dict(document_id=Path(source).stem, source_document=source)
        metadata.update(enrich(row, context, pages or {}))
    metadata.update(source_file=source, page_number=row["page"])
    return Document(
        id=f"{metadata.get('document_id') or source}:{row['id']}", page_content=row["text"], metadata=metadata
    )


class Encoder(Embeddings):
    def embed_documents(self, texts):
        return self.encode(texts).tolist() if texts else []

    def embed_query(self, text):
        return self.encode([PREFIX + text])[0].tolist()

    def __init__(self):
        model = MODEL / "model_quantized.onnx"
        if not model.exists():
            raise ValueError("Run python scripts/download_model.py first.")
        self.tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
        self.tokenizer = self.tokenizer.compile()

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])

    def encode(self, texts):
        vectors = []
        for i in range(0, len(texts), 16):
            rows = [e.ids for e in self.tokenizer.encode_batch(texts[i : i + 16])]
            size = max(map(len, rows))
            if size > 512:
                raise ValueError("Input exceeds 512 tokens. Shorten your question or chunk.")
            ids = np.zeros((len(rows), size), dtype=np.int64)
            for j, row in enumerate(rows):
                ids[j, : len(row)] = row
            inputs = dict(
                input_ids=ids, attention_mask=(ids != 0).astype(np.int64), token_type_ids=np.zeros_like(ids)
            )
            try:
                vectors.append(self.session.run(None, inputs)[0][:, 0, :])
            except Exception as exc:
                raise ValueError("BGE inference failed. Check the local ONNX model.") from exc
        out = np.ascontiguousarray(np.vstack(vectors), dtype="float32")
        faiss.normalize_L2(out)
        return out


def build(pdf, target, encoder, baseline=False, *, prepared=None, context=None, batches=None):
    rows, parents, warnings = prepared if prepared is not None else extract(pdf, encoder.tokenizer, baseline)
    if not rows:
        raise ValueError("No searchable records")
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if context and (context["sha256"] != digest or context["source_document"] != pdf.name):
        raise ValueError("Financial metadata does not match PDF")
    vec = np.empty((len(rows), 384), dtype="float32")
    for start in range(0, len(rows), 64):
        group = rows[start : start + 64]
        if batches is None:
            docs = [document(dict(row, id=f"E{i}"), pdf.name, context)
                    for i, row in enumerate(group, start + 1)]
            vectors = encoder.embed_documents([d.page_content for d in docs])
        else:
            vectors = next(batches)
        batch = np.asarray(vectors, dtype="float32")
        if batch.shape != (len(group), 384) or not np.isfinite(batch).all():
            raise ValueError("Invalid BGE embedding matrix")
        vec[start : start + len(group)] = batch
    meta = dict(
        source=pdf.name,
        sha256=digest,
        baseline=baseline,
        rows=rows,
        parents=parents,
        warnings=warnings,
        version="bge-small-v1.5-ea104d-1",
    )
    target.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        np.savez_compressed(tmp, vectors=vec, metadata=json.dumps(meta))
    os.replace(tmp.name, target)
    return meta


class Report:
    def __init__(self, path, encoder):
        self.encoder = encoder
        with np.load(path, allow_pickle=False) as data:
            self.meta = json.loads(str(data["metadata"]))
            vec = data["vectors"]
        if (
            self.meta["version"] != "bge-small-v1.5-ea104d-1"
            or vec.shape != (len(self.meta["rows"]), 384)
            or not np.isfinite(vec).all()
        ):
            raise ValueError("Incompatible snapshot. Reindex the report.")
        filename = Path(self.meta["source"]).name
        metadata = ROOT / "data" / "metadata" / (Path(filename).stem + ".json")
        self.data = None
        if metadata.exists() and not self.meta["baseline"]:
            data = json.loads(metadata.read_text(encoding="utf8"))
            if data["document"]["sha256"] == self.meta["sha256"]:
                self.data = data
        doc = (
            self.data["document"]
            if self.data
            else dict(source_document=filename, document_id=Path(filename).stem)
        )
        pages = self.data["pages"] if self.data else {}
        for row in self.meta["rows"]:
            row.update(enrich(row, doc, pages))
        self.index = faiss.IndexFlatIP(384)
        self.index.add(vec)
        self.passages=PassageIndex(self)

    def search(self, question, k=5):
        if not question.strip() or k < 1:
            raise ValueError("Enter a question and a positive result count.")
        parts = [question]
        if not self.meta["baseline"]:
            clauses = re.split(
                r"\s+(?:and|also)\s+(?=(?:what|where|who|why|how|explain|the (?:location|name|address|reason|city))\b)|[?;]\s+(?=\w)",
                question,
                flags=re.I,
            )
            if len(clauses) > 1:
                parts = [s.strip(" ,") for s in clauses if s.strip(" ,")][:k] or parts
        vectors = np.asarray([self.encoder.embed_query(s) for s in parts], dtype="float32")
        scores, ids = self.index.search(vectors, self.index.ntotal)
        rankings = []
        for q, distances, indices in zip(parts, scores, ids):
            parent = bool(re.search(r"\bparent\b|standalone|unconsolidated", q, re.I))
            terms = words(q)
            years = set(YEAR.findall(q))
            candidates = []
            for score, i in zip(distances, indices):
                row = self.meta["rows"][i]
                rank = float(score)
                if rankings and re.search(r"footnote|relationship|explain|definition", q, re.I):
                    anchor = self.meta["rows"][rankings[0][0][1]]
                    if row["kind"] == "text" and row["page"] == anchor["page"]:
                        rank += 0.55
                if row["kind"] == "row":
                    caption = row["caption"].lower()
                    label = words(row["label"].split(":")[-1])
                    overlap = len(terms & label)
                    if overlap:
                        rank += 0.32 * 2 * overlap / (len(terms) + len(label))
                        if label <= terms:
                            rank += 0.08
                        if "consolidated" in caption and not parent:
                            rank += 0.055
                    if "parent company" in caption:
                        rank += 0.22 if parent else -0.32
                    if years and not years <= set(YEAR.findall(" ".join(row["values"]))):
                        rank -= 0.2
                candidates.append((rank, int(i), float(score)))
            rankings.append(sorted(candidates, reverse=True))
        result = {}
        for group in zip(*rankings):
            for _, i, score in group:
                result.setdefault(i, dict(self.meta["rows"][i], id=f"E{i + 1}", score=score))
                if len(result) == k:
                    return list(result.values())
        return list(result.values())
