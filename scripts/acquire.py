import datetime
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

root = Path("data/paints/source")
root.mkdir(exist_ok=True, parents=True)


def fetch(pair):
    key, url = pair
    pdf = root / (key + ".pdf")
    meta = pdf.with_suffix(".json")
    expected = json.loads(Path("scripts/pinned.json").read_text())[key]
    if (
        pdf.exists()
        and hashlib.sha256(pdf.read_bytes()).hexdigest() == expected
        and meta.exists()
        and json.loads(meta.read_text())["url"] == url
    ):
        return
    try:
        r = httpx.get(
            url,
            follow_redirects=True,
            timeout=90,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        r.raise_for_status()
        if not r.content.startswith(b"%PDF") or b"%%EOF" not in r.content[-4096:]:
            raise ValueError("Invalid PDF")
        if hashlib.sha256(r.content).hexdigest() != expected:
            raise ValueError("Issuer PDF changed. Review before updating pins.")
        pdf.write_bytes(r.content)
        meta.write_text(
            json.dumps(
                dict(
                    url=url,
                    downloaded=datetime.date.today().isoformat(),
                    sha256=hashlib.sha256(r.content).hexdigest(),
                )
            )
        )
        print(key, len(r.content), flush=True)
    except (ValueError, OSError, httpx.HTTPError) as e:
        print(key, str(e)[:100], flush=True)
        return key


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        failed = list(
            pool.map(fetch, json.loads(Path("scripts/paints.json").read_text()).items())
        )

    if any(failed):
        raise SystemExit("Missing reports. Review download errors above.")
