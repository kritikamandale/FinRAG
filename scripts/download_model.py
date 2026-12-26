"""Fetch only the pinned model and tokenizer. No remote Python code."""
from pathlib import Path
import hashlib
from urllib.request import urlopen
from shutil import copyfileobj

REV = "ea104dacec62c0de699686887e3f920caeb4f3e3"
BASE = f"https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/{REV}/"
folder = Path(__file__).resolve().parents[1] / "models"
folder.mkdir(exist_ok=True)
files = {
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "onnx/model_quantized.onnx": "6c9c6101a956d62dfb5e7190c538226c0c5bb9cb27b651234b6df063ee7dbfe4",
}
for name, expected in files.items():
    target = folder / Path(name).name
    temp = target.with_suffix(".part")
    with urlopen(BASE + name, timeout=120) as response, temp.open("wb") as out:
        copyfileobj(response, out)
    if hashlib.sha256(temp.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {name}")
    temp.replace(target)
    print(target, target.stat().st_size)
