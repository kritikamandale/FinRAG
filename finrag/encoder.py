"""Local BGE embeddings and exact vector search. No PDF or index-building imports."""

import os

import numpy as np
import onnxruntime as ort
from langchain_core.embeddings import Embeddings
from tokenizers import Tokenizer

from .paints import ROOT

ort.disable_telemetry_events()  # The library would otherwise report its own usage.
MODEL = ROOT / "models"
PREFIX = "Represent this sentence for searching relevant passages: "


def normalize(matrix):
    """Scale rows to unit length. Zero rows stay zero."""
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    return np.divide(matrix, lengths, out=np.zeros_like(matrix), where=lengths > 0)


class FlatIndex:
    """Exhaustive inner-product search, the same ranking as a flat FAISS index."""

    def __init__(self, matrix):
        if matrix.ndim != 2 or matrix.dtype != np.float32:
            raise ValueError("Invalid embedding matrix")
        self.matrix = matrix
        self.ntotal, self.d = matrix.shape

    def search(self, queries, k):
        scores = np.asarray(queries, dtype="float32") @ self.matrix.T
        order = np.argsort(-scores, axis=1, kind="stable")[:, :k]
        return np.take_along_axis(scores, order, axis=1), order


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
        opts.intra_op_num_threads = min(4, os.cpu_count() or 1)
        # Return inference memory to the system instead of keeping a growing arena.
        opts.enable_cpu_mem_arena = False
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
        return normalize(np.ascontiguousarray(np.vstack(vectors), dtype="float32"))
