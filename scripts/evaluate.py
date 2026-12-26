"""Run the same scoped financial route as /api/ask. Gemini requires explicit opt-in."""

import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from finrag.answers import MISSING
from finrag.finance import financial
from finrag.provider import ProviderError

BASE = Path("evaluation")


def key(r):
    return tuple(r[k] for k in ("document_id", "page", "metric", "year"))


def score(c, res):
    gold = c["expected_sources"]
    found = res["candidates"][:5]
    targets = set(map(key, gold))
    matches = [i for i, r in enumerate(found, 1) if key(r) in targets]
    fields = ("value", "unit", "currency")

    def supported(r):
        return any(key(r) == key(g) and all(r[k] == g[k] for k in fields) for g in gold)

    used = res["used"]
    cited = {(r["document"], r["page"]) for r in res["sources"] if r["cited"]}
    expected = {(g["source_document"], g["page"]) for g in gold}
    pages = {
        (r["source_document"], r["page"])
        for r in used
        if f"[{r['document_id']} p. {r['page']}]" in res["answer"]
    }
    abstain = res["answer"] == MISSING and not used
    numeric = res["values"] == c["expected_answer"] if gold else None
    units = res["unit"] == c["unit"] and bool(used) and all(supported(r) for r in used) if gold else None
    correct = (
        bool(numeric and units and targets == set(map(key, used)) and pages == cited == expected)
        if gold
        else abstain
    )
    claims = res["claims"]
    wanted = {f"F{i}": r["value"] for i, r in enumerate(found) if supported(r)}
    model = (
        isinstance(claims, list)
        and len(claims) == len(gold)
        and len(wanted) == len(gold)
        and all(isinstance(v, dict) and isinstance(v.get("id"), str) for v in claims)
        and {v["id"]: v.get("value") for v in claims} == wanted
    )
    docs = {r["document_id"] for r in found if key(r) in targets}
    return dict(
        recall=len(matches) / len(gold) if gold else None,
        precision=len(matches) / 5 if gold else None,
        mrr=(1 / matches[0] if matches else 0) if gold else None,
        docs=len(docs) / len(c["reports"]) if gold else None,
        model=model,
        numeric=numeric,
        correct=correct,
        calculation=numeric if c["operation"] else None,
        citation=len(cited & expected & pages) / len(cited) if cited else None,
        completeness=len(cited & expected & pages) / len(expected) if gold else None,
        unsupported=sum(not supported(r) for r in used) / len(used) if used else None,
        unavailable=abstain if not gold else None,
        scope=(set(map(key, used)) == targets and all(r["document_id"] in c["reports"] for r in found)),
        cross=docs == set(c["reports"]) if len(c["reports"]) > 1 else None,
        units=units,
    )


def run():
    load_dotenv(".env")
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--integration", action="store_true", help="Keep separate LangChain results")
    args = p.parse_args()
    path = BASE / ("gemini.json" if args.live else "local.json")
    if args.integration:
        path = path.with_name("langchain-" + path.name)
    cases = json.loads((BASE / "questions.json").read_text())
    model = os.getenv("GEMINI_MODEL") if args.live else "local"
    results = json.loads(path.read_text()) if args.resume and path.exists() else []
    docs = {k: json.loads(Path(f"data/metadata/{k}.json").read_text()) for c in cases for k in c["reports"]}
    for c in cases:
        inputs = [docs[k] for k in c["reports"]]
        fingerprint = hashlib.sha256(
            json.dumps([c, model, [d["facts"] for d in inputs]]).encode()
        ).hexdigest()
        if any(r["fingerprint"] == fingerprint for r in results):
            continue
        for attempt in range(4):
            try:
                res = financial(c["question"], inputs, args.live)
                break
            except ProviderError as e:
                code = getattr(e, "code", 0)
                print("Provider error", code, flush=True)
                if code not in (0, 429, 500, 502, 503, 504) or attempt == 3:
                    raise SystemExit("Provider unavailable. Resume later.")
                time.sleep(22 * (attempt + 1))
        if res is None:
            raise ValueError(c["id"])
        metrics = score(c, res)
        if not args.live:
            metrics["model"] = None
        results = [r for r in results if r["id"] != c["id"]]
        results.append(
            dict(
                id=c["id"],
                model=model,
                time=datetime.now(timezone.utc).isoformat(),
                fingerprint=fingerprint,
                answer=res["answer"],
                claims=res["claims"],
                candidates=[[*key(r), r["value"]] for r in res["candidates"]],
                metrics=metrics,
            )
        )
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(results, indent=2))
        tmp.replace(path)
        print(c["id"], metrics["correct"], metrics["model"], flush=True)
        if args.live:
            time.sleep(4.2)


if __name__ == "__main__":
    run()
