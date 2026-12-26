"""Regression probes for layout screening, streamed embedding and grounding."""
import json
import numpy as np
import pymupdf
import pytest

from finrag import api, ingest_worker
from finrag.extract import _possible_grid
from finrag.index import build


def test_grid_screen():
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.draw_line((10, 10), (400, 10))
        page.draw_line((10, 40), (400, 40))
        assert not _possible_grid(page)
        page.draw_line((10, 10), (10, 40))
        assert _possible_grid(page)


def test_upload_order(tmp_path):
    # Cross the 64-record boundary and include a final partial batch.
    path = tmp_path / "fixture.pdf"
    with pymupdf.open() as doc:
        for n in range(67):
            doc.new_page().insert_text((50, 100), f"Annual sales and expenses in region {n}.")
        doc.save(path)
    build(path, tmp_path / "serial.npz", ingest_worker.UploadEncoder())
    ingest_worker.main(tmp_path, "fixture")
    with np.load(tmp_path / "serial.npz") as ref, np.load(path.with_suffix(".npz")) as actual:
        assert json.loads(str(ref["metadata"])) == json.loads(str(actual["metadata"]))
        assert len(actual["vectors"]) == 67
        np.testing.assert_allclose(actual["vectors"], ref["vectors"], atol=1e-6)


@pytest.mark.parametrize("number", [46,50,54,55,59,62])
def test_narrative_regression(number):
    cases = json.loads((api.ROOT/"evaluation/independent/questions.json").read_bytes())
    q = cases[number-1]
    key = q["reports"][0]
    if not (api.LIBRARY/(key+".npz")).exists():
        pytest.skip("Public report index required")
    title, path, idx = api.lookup(key)
    result = api.ask_reports(q["question"], [(key, title, path, api.report(idx))])
    for ref in q["evidence"]:
        assert any(s["cited"] and s["page"] == ref["page"] and
                   ref["evidence"] in s["text"] and s["text"] in result["answer"]
                   for s in result["sources"])
