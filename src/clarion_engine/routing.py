"""Local intent routing. A domain suggestion conveys no permissions."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .providers import Provider, rank

EXAMPLES = {
    "calendar": (
        "Plan an appointment with a colleague",
        "Schedule a meeting or a call",
        "Find time on the calendar for a discussion",
    ),
    "content": (
        "Prepare a short video clip from my best upload",
        "Choose a video by views, shares or watch time",
        "Create a highlight reel from my top performing video",
    ),
    "documents": (
        "Prepare a monthly sales report for a colleague",
        "Analyze sales and summarize the results",
        "Create a revenue report",
    ),
    "unknown": (
        "Unrelated request outside these tasks",
        "Other action or unsupported task",
        "Write a story, answer a general question or find a file",
    ),
}
PATTERNS = {
    "calendar": (
        r"\b(meeting|calendar|appointment|chat|conversation|"
        r"call|conference|sync|catch[- ]up)\b"
    ),
    "content": r"\b(videos?|uploads?|clips?|shorts?|reels?|highlights?)\b",
    "documents": r"\b(sales|revenue|turnover figures|reports?)\b",
}


def matches(text: str) -> tuple[str, ...]:
    return tuple(k for k, v in PATTERNS.items() if re.search(v, text, re.I))


@dataclass(frozen=True)
class Route:
    domain: str
    method: str
    scores: tuple[tuple[str, float], ...] = ()
    calls: int = 0
    tokens: int = 0


class Router(Protocol):
    def route(self, text: str) -> Route: ...


class Rules:
    def route(self, text: str) -> Route:
        found = matches(text)
        return Route(found[0] if len(found) == 1 else "unknown", "rules")


class LanguageModel:
    def __init__(self, provider: Provider):
        self.provider = provider

    def route(self, text: str) -> Route:
        result = rank(
            self.provider,
            "Classify the task: " + text,
            ("meeting scheduling", "video selection", "sales reporting", "other"),
        )
        scores = tuple(zip(EXAMPLES, result.probabilities, strict=True))
        return Route(
            max(scores, key=lambda pair: pair[1])[0], "smollm", scores, 1, result.prompt_tokens
        )


class MiniLM:
    """Mean-pool a local sentence encoder and retain per-domain cosine similarities."""

    def __init__(self, root: Path):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        config = ort.SessionOptions()
        config.intra_op_num_threads = 4
        self.model = ort.InferenceSession(
            str(root / "onnx/model_quint8_avx2.onnx"), config, providers=["CPUExecutionProvider"]
        )
        self.refs = {}
        self.setup_tokens = 0
        self.setup_calls = 0
        for domain, phrases in EXAMPLES.items():
            vectors = []
            for phrase in phrases:
                vector, size = self._encode(phrase)
                self.setup_tokens += size
                self.setup_calls += 1
                vectors.append(vector)
            self.refs[domain] = vectors

    def _encode(self, text: str):
        import numpy as np

        entry = self.tokenizer.encode(text)
        if len(entry.ids) > 256:
            raise ValueError("Input exceeds the encoder budget")
        inputs = {
            key: np.array([v], dtype=np.int64)
            for key, v in (
                ("input_ids", entry.ids),
                ("attention_mask", entry.attention_mask),
                ("token_type_ids", entry.type_ids),
            )
        }
        states = self.model.run(["last_hidden_state"], inputs)[0][0]
        vector = states.mean(axis=0)
        norm = np.linalg.norm(vector)
        if not np.isfinite(norm) or norm == 0:
            raise ValueError("Invalid embedding")
        return vector / norm, len(entry.ids)

    def route(self, text: str) -> Route:
        vector, tokens = self._encode(text)
        scores = tuple(
            (domain, max(float(v @ vector) for v in vectors))
            for domain, vectors in self.refs.items()
        )
        best = max(scores, key=lambda pair: pair[1])
        return Route(best[0] if best[1] >= 0.30 else "unknown", "minilm", scores, 1, tokens)


class Hybrid:
    def __init__(self, fallback: Router):
        self.fallback = fallback

    def route(self, text: str) -> Route:
        if matches(text):
            return Rules().route(text)
        return self.fallback.route(text)


def local_router(name: str, root: Path) -> Router:
    if name == "rules":
        return Rules()
    if name in ("smollm", "minilm", "hybrid"):
        folder = root if name == "smollm" else root / "minilm"
        model = "model_quantized.onnx" if name == "smollm" else "model_quint8_avx2.onnx"
        if not (folder / "tokenizer.json").is_file() or not (folder / "onnx" / model).is_file():
            raise FileNotFoundError(f"Missing local model in {folder}. See the reproduction guide.")
    if name == "smollm":
        from .providers import SmolLM

        return LanguageModel(SmolLM(root))
    if name in ("minilm", "hybrid"):
        encoder = MiniLM(root / "minilm")
        return Hybrid(encoder) if name == "hybrid" else encoder
    raise ValueError("Unknown routing mode")
