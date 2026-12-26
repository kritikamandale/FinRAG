"""Private child process. Only parse the copy in the request's temporary directory."""
import json
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from pathlib import Path
import sys
import pymupdf
from . import index
from .index import build, Encoder


class UploadEncoder(Encoder):
    """Group similar lengths to limit padding, then restore original record order."""
    def embed_documents(self, texts):
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        batch = super().embed_documents([texts[i] for i in order])
        result = [None] * len(texts)
        for i, vector in zip(order, batch, strict=True):
            result[i] = vector
        return result


def main(folder, key):
    source = folder / (key + ".pdf")
    with pymupdf.open(source) as doc:
        if doc.needs_pass or not 1 <= len(doc) <= 250:
            raise ValueError("Invalid page count or encrypted file")
        pages = len(doc)
    encoder = UploadEncoder()
    # Keep PDF access on one thread. Only immutable text crosses into ONNX.
    ready, pending = [], deque()
    submitted = 0
    with ThreadPoolExecutor(max_workers=1) as pool:
        def submit(rows, final=False):
            nonlocal submitted
            while submitted < len(rows) and (final or len(rows) - submitted >= 64):
                if len(pending) >= 2:
                    ready.append(pending.popleft().result())
                texts = [row["text"] for row in rows[submitted:submitted + 64]]
                pending.append(pool.submit(encoder.embed_documents, texts))
                submitted += len(texts)

        prepared = index.extract(source, encoder.tokenizer, on_page=submit, screen_grids=True)
        submit(prepared[0], final=True)
        ready.extend(future.result() for future in pending)
    result = build(source, folder / (key + ".npz"), encoder, prepared=prepared, batches=iter(ready))
    info = dict(pages=pages, chunks=len(result["rows"]), tables=len(result["parents"]),
                tableRows=sum(r["kind"] == "row" for r in result["rows"]))
    (folder / "stats.json").write_text(json.dumps(info))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
