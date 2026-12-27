"""Frozen questions and PDFium page labels. No retriever training."""

from pathlib import Path
from statistics import mean
from finrag.research import BASE, read, store, vector
from finrag.paints import save


def run():
    summary = {}
    for split in ["development", "heldout"]:
        scores = []
        for case in read(Path("evaluation") / (split + ".json")):
            if case["category"] != "narrative":
                continue
            key = case["keys"][0]
            rows, index = store(
                key, (BASE / "chunks" / f"{key}.json").stat().st_mtime_ns
            )
            _, indices = index.search(vector(case["question"].lower()), index.ntotal)
            pages = []
            for i in indices[0]:
                row = rows[i]
                if row["basis"] != "standalone" and row["page"] not in pages:
                    pages.append(row["page"])
                if len(pages) == 3:
                    break
            scores.append(len(set(pages) & set(case["pages"])) / len(case["pages"]))
        summary[split] = dict(n=len(scores), dense_page_recall_at_3=mean(scores))
    print(summary)
    save(Path("evaluation/dense.json"), summary)


if __name__ == "__main__":
    run()
