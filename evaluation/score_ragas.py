"""Run with the separate evaluation environment, no model API or telemetry."""

import asyncio
import json
import os
import statistics
from pathlib import Path

os.environ["RAGAS_DO_NOT_TRACK"] = "true"
os.environ["HF_HUB_OFFLINE"] = "1"
import pyarrow  # noqa: F401 - initialize native dependencies before datasets on Windows
from ragas.dataset_schema import SingleTurnSample
from ragas.metrics import NonLLMContextPrecisionWithReference, NonLLMContextRecall
from ragas.metrics._string import ExactMatch


async def main():
    folder = Path(__file__).parent
    data = json.loads((folder / "ranking_comparison.json").read_bytes())
    metrics = [
        NonLLMContextPrecisionWithReference(distance_measure=ExactMatch()),
        NonLLMContextRecall(_distance_measure=ExactMatch()),
    ]
    out = {}
    for mode in data["summary"]:
        rows = [r for r in data["cases"] if r["mode"] == mode]
        for metric in metrics:
            values = []
            for row in rows:
                ids = list(dict.fromkeys(f"{row['key']}#{p}" for p in row["pages"]))
                sample = SingleTurnSample(
                    user_input=row["question"],
                    retrieved_contexts=ids,
                    reference_contexts=[f"{row['key']}#{row['page']}"],
                )
                values.append(
                    float(await metric.single_turn_ascore(sample)) if ids else 0.0
                )
            out.setdefault(mode, {})[metric.name] = round(statistics.mean(values), 6)
    print(out)
    (folder / "ragas_pages.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(main())
    finally:
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()
        asyncio.set_event_loop(None)
