"""Install immutable tokenizer and ONNX assets without remote model code."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

REV = "a09144355adeed5f58c8ed011d209bf8ee5a1fec"
DIR = Path(__file__).resolve().parents[1] / "models" / "reranker"
FILES = {
    "onnx/model_quantized.onnx": "e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
}


def valid(data, expected):
    return hashlib.sha256(data).hexdigest() == expected


if __name__ == "__main__":
    DIR.mkdir(exist_ok=True, parents=True)
    for name, expected in FILES.items():
        target = DIR / Path(name).name
        if target.exists() and valid(target.read_bytes(), expected):
            continue
        with urlopen(
            f"https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/resolve/{REV}/{name}",
            timeout=90,
        ) as src:
            data = src.read()
        if not valid(data, expected):
            raise ValueError(name)
        tmp = target.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(target)
        print(target.name, hashlib.sha256(data).hexdigest())
