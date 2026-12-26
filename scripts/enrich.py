"""Recreate financial metadata without changing embeddings or source documents."""

import hashlib
import json
import re

from finrag.statements import analyze
from scripts.expand import APPROVED
from scripts.pages import CACHE, DATA, locate, original

DEST = DATA / "metadata"


def main():
    DEST.mkdir(exist_ok=True)
    seen = set()
    for k in list(original) + APPROVED:
        doc = json.loads((CACHE / f"{k}.json").read_text())
        if doc["sha256"] in seen or hashlib.sha256(locate(k).read_bytes()).hexdigest() != doc["sha256"]:
            raise ValueError(f"{k}: duplicate or changed PDF")
        seen.add(doc["sha256"])
        if not doc["period_end"]:
            match = re.search(
                r"fiscal year ended ([A-Za-z]+ \d{1,2}, 20\d\d)",
                " ".join(" ".join(doc["pages"]).split()),
                re.I,
            )
            if match:
                doc["period_end"] = match[1]
        if not doc["identity_match"] or not doc["period_end"] or not doc["period_end"].endswith(k[-4:]):
            raise ValueError(k)
        data = analyze(doc)
        file = DEST / f"{k}.json"
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf8")
        tmp.replace(file)
        print(
            k,
            len(data["tables"]),
            len({r["metric"] for r in data["facts"] if r["year"] == doc["fiscal_year"]}),
            len(data["issues"]),
        )


if __name__ == "__main__":
    main()
