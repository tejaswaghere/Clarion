"""Explicit opt-in downloads for local models and DelegationCheck."""

import argparse
import json
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen

MODEL = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
DATA = "19282e7c8165d44aae39dd7eabae3a2e21e42311"
MINILM = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
ROOT = Path(".cache/research")
SOURCES = {
    "minilm": (
        f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{MINILM}/",
        ["onnx/model_quint8_avx2.onnx", "tokenizer.json"],
    ),
    "model": (
        f"https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/{MODEL}/",
        ["onnx/model_quantized.onnx", "tokenizer.json", "tokenizer_config.json"],
    ),
    "data": (
        f"https://raw.githubusercontent.com/PieLord757/delegation-check/{DATA}/",
        [
            "delegationcheck_v1_0.jsonl",
            "data/reference/expert_majority_reference.csv",
            "LICENSE-DATA.md",
            "BENCHMARK_USE.md",
        ],
    ),
}


def check(file: Path, expected: str) -> None:
    with file.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError(f"Artifact differs from recorded run: {file}")


def fetch(group: str) -> None:
    hashes = json.loads(Path(__file__).with_name("checksums.json").read_text())
    base, files = SOURCES[group]
    for name in files:
        key = "minilm/" + name if group == "minilm" else name
        dest = ROOT / key
        if dest.exists():
            check(dest, hashes[key])
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        temp = dest.with_suffix(".partial")
        with urlopen(base + name, timeout=90) as response, temp.open("wb") as target:
            copyfileobj(response, target)
        if group == "model" and name.endswith(".onnx") and temp.stat().st_size != 137147981:
            raise ValueError("Unexpected model size")
        check(temp, hashes[key])
        temp.replace(dest)
        print(dest, dest.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=SOURCES)
    fetch(parser.parse_args().group)
