"""Per-filing BM25 and rank fusion over metadata-filtered dense results."""

import os
import re
from collections import Counter, defaultdict
from functools import lru_cache
from math import log

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from scripts.download_reranker import DIR, FILES, valid

from .encoder import inference


def tokenize(text):
    return re.findall(r"[a-z0-9]{3,}", text.lower())


class BM25:
    def __init__(self, rows):
        self.postings = defaultdict(list)
        self.lengths = []
        for i, row in enumerate(rows):
            words = tokenize(row["text"])
            self.lengths.append(len(words))
            for term, freq in Counter(words).items():
                self.postings[term].append((i, freq))
        self.avg = max(1, sum(self.lengths) / max(1, len(rows)))

    def rank(self, terms, eligible):
        scores = Counter()
        for term in sorted(terms):
            hits = self.postings.get(term, ())
            idf = log(1 + (len(self.lengths) - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, f in hits:
                if i in eligible:
                    scores[i] += (
                        idf
                        * f
                        * 2.5
                        / (f + 1.5 * (0.25 + 0.75 * self.lengths[i] / self.avg))
                    )
        return [i for i, _ in scores.most_common()]


def fusion(*lists):
    scores = Counter()
    for order in lists:
        for rank, i in enumerate(order, 1):
            scores[i] += 1 / (60 + rank)
    return scores


@lru_cache(maxsize=1)
def model():
    if not all((DIR / name.split("/")[-1]).is_file() for name in FILES):
        return None
    for name, expected in FILES.items():
        if not valid((DIR / name.split("/")[-1]).read_bytes(), expected):
            raise ValueError("Reranker checksum mismatch")
    tok = Tokenizer.from_file(str(DIR / "tokenizer.json"))
    tok = tok.compile()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.enable_cpu_mem_arena = False  # As in the encoder. A growing arena doubled the memory in use.
    return tok, ort.InferenceSession(
        str(DIR / "model_quantized.onnx"), opts, providers=["CPUExecutionProvider"]
    )


def neural(query, passages):
    tok, session = model()
    # BERT format [CLS] query [SEP] passage [SEP]. Clip before padding.
    query_tokens, *docs = tok.encode_batch([query[:360], *passages])
    prefix = (
        query_tokens.ids[:63] + [query_tokens.ids[-1]]
        if len(query_tokens.ids) > 64
        else query_tokens.ids
    )
    pairs = [prefix + d.ids[1:-1][: 255 - len(prefix)] + [d.ids[-1]] for d in docs]
    ids = np.zeros((len(pairs), max(map(len, pairs))), dtype=np.int64)
    types = np.zeros_like(ids)
    for i, row in enumerate(pairs):
        ids[i, : len(row)] = row
        types[i, len(prefix) : len(row)] = 1
    inputs = dict(
        input_ids=ids, attention_mask=(ids != 0).astype(np.int64), token_type_ids=types
    )
    with inference:
        return session.run(None, {v.name: inputs[v.name] for v in session.get_inputs()})[0].reshape(-1)


# Raw cross-encoder score. On 57 answerable questions the best sentence scored above -0.5, and on
# questions with a false premise mostly below -2. See docs/FINANCIAL_ACCURACY_AUDIT.md.
ANSWERS = -1.5


def answers(query, passages):
    """Whether any passage answers the question, not just shares its words. True without the model."""
    return not model() or float(max(neural(query, passages))) >= ANSWERS


def rerank(query, rows, terms, ranked, lexical, depth):
    domain = [i for _, i in sorted(ranked, reverse=True)]
    mode = os.getenv("FINRAG_RANKING", "baseline")
    if not domain or mode == "baseline":
        return domain[:depth]
    dense = [i for _, i in ranked]
    sparse = lexical().rank(terms, set(dense))
    fused = fusion(domain, dense, sparse)
    # Retain candidates with strong section/phrase evidence even if one ranker misses them.
    pool = list(dict.fromkeys(domain[:4] + [i for i, _ in fused.most_common(4)]))
    features = {i: score + 8 * fused[i] for score, i in ranked}
    if mode == "neural" and len(pool) > depth and model():
        logits = neural(query, [rows[i]["text"] for i in pool])
        for i, value in zip(pool, logits, strict=True):
            features[i] += 0.32 * float(np.tanh(value / 5))
    return sorted(pool, key=features.get, reverse=True)[:depth]
