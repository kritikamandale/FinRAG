import numpy as np

from finrag.paints import BASE, URLS, AnnualReport, read
from finrag.research import source, store


def test_corpus():
    catalog = read(BASE / "catalog.json")
    assert len(set(m["sha256"] for m in catalog.values())) == len(URLS) == 35
    for key, meta in catalog.items():
        assert source(key).is_file()
        assert next(AnnualReport(key).lazy_load()).metadata["page"] == 1
        rows, index = store(key, (BASE / "chunks" / f"{key}.json").stat().st_mtime_ns)
        a = np.load(BASE / "embeddings" / f"{key}.npy", allow_pickle=False)
        assert a.shape == (len(rows), 384)
        assert a.dtype == np.float16  # Half precision on disk, so measure lengths in full precision.
        assert np.allclose(np.linalg.norm(a.astype("float32"), axis=1), 1, atol=2e-4)
        held = index.reconstruct_n(0, index.ntotal) if hasattr(index, "reconstruct_n") else index.matrix
        assert index.ntotal == len(rows) and np.array_equal(a, held)
        facts = read(BASE / "facts" / f"{key}.json")
        assert all(
            r["url"] == meta["url"] and 1 <= r["page"] <= meta["pages"] for r in facts
        )
