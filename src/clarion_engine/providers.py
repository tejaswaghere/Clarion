"""Constrained single-token intent ranking. Providers never execute actions."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from math import exp, isfinite
from pathlib import Path
from typing import Protocol

from .decision import normalize
from .workflow import Request


@dataclass(frozen=True)
class Scores:
    logits: tuple[float, ...]
    prompt_tokens: int
    completion_tokens: int = 0


class Provider(Protocol):
    def score(self, prompt: str, letters: str) -> Scores: ...


@dataclass(frozen=True)
class Fixed:
    logits: tuple[float, ...]

    def score(self, prompt: str, letters: str) -> Scores:
        return Scores(self.logits, 0)


@dataclass(frozen=True)
class Ranking:
    options: tuple[str, ...]
    probabilities: tuple[float, ...]
    prompt_tokens: int
    completion_tokens: int


def rank(provider: Provider, instruction: str, options: Sequence[str]) -> Ranking:
    labels = tuple(dict.fromkeys(x.strip() for x in options))
    if not instruction.strip() or not 1 <= len(labels) <= 26 or any(not x for x in labels):
        raise ValueError("Invalid choice set")
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[: len(labels)]
    menu = "\n".join(f"{a}. {b}" for a, b in zip(letters, labels, strict=True))
    result = provider.score(f"{instruction}\n{menu}\nAnswer with one letter.", letters)
    if (
        len(result.logits) != len(labels)
        or not all(map(isfinite, result.logits))
        or min(result.prompt_tokens, result.completion_tokens) < 0
    ):
        raise ValueError("Invalid provider output")
    peak = max(result.logits)
    p = normalize([exp(x - peak) for x in result.logits])
    return Ranking(labels, p, result.prompt_tokens, result.completion_tokens)


def infer(provider: Provider, request: Request) -> tuple[Request, Ranking]:
    result = rank(
        provider, "Which interpretation is meant? " + request.instruction, request.options
    )
    return replace(request, prior=result.probabilities), result


@dataclass(frozen=True)
class Generation:
    text: str
    prompt_tokens: int
    completion_tokens: int
    stopped: bool


def parse_intents(text: str, options: Sequence[str]) -> tuple[str, ...]:
    """Accept an exact nonempty JSON array of supported IDs. Never interpret code."""
    import json

    raw = json.loads(text)
    if (
        not isinstance(raw, list)
        or not raw
        or any(not isinstance(x, str) or x not in options for x in raw)
    ):
        raise ValueError("Expected a nonempty list of allowed IDs")
    return tuple(dict.fromkeys(raw))


class SmolLM:
    """CPU scoring for the pinned SmolLM2 ONNX export. No network or remote code."""

    def __init__(self, root: Path):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.model = ort.InferenceSession(
            str(root / "onnx/model_quantized.onnx"), opts, providers=["CPUExecutionProvider"]
        )

    def _inputs(self, prompt: str) -> dict:
        import numpy as np

        chat = (
            "<|im_start|>system\nYou are a helpful AI assistant named SmolLM, "
            "trained by Hugging Face<|im_end|>\n<|im_start|>user\n"
            + prompt
            + "<|im_end|>\n<|im_start|>assistant\n"
        )
        tokens = self.tokenizer.encode(chat).ids
        if len(tokens) > 2048:
            raise ValueError("Prompt exceeds evaluation budget")
        ids = np.array([tokens], dtype=np.int64)
        feed = {
            "input_ids": ids,
            "attention_mask": np.ones_like(ids),
            "position_ids": np.arange(len(tokens), dtype=np.int64)[None, :],
        }
        for node in self.model.get_inputs()[3:]:
            feed[node.name] = np.empty((1, 3, 0, 64), dtype=np.float32)
        return feed

    def generate(
        self, prompt: str, max_tokens: int = 48, allowed: Sequence[str] | None = None
    ) -> Generation:
        import numpy as np

        feed = self._inputs(prompt)
        length = feed["input_ids"].shape[1]
        if max_tokens < 1 or length + max_tokens > 2048:
            raise ValueError("Invalid generation budget")
        generated = []
        stop = self.tokenizer.token_to_id("<|im_end|>")
        cache_names = [node.name for node in self.model.get_inputs()[3:]]
        paths = None
        if allowed is not None:
            paths = [
                [*self.tokenizer.encode(text, add_special_tokens=False).ids, stop]
                for text in allowed
            ]
            if not paths or any(len(path) > max_tokens for path in paths):
                raise ValueError("Empty or oversized output vocabulary")
        stopped = False
        for i in range(max_tokens):
            logits, *kv = self.model.run(None, feed)
            if paths is None:
                token = int(logits[0, -1].argmax())
            else:
                possible = sorted({path[i] for path in paths})
                token = max(possible, key=lambda t: float(logits[0, -1, t]))
                paths = [path for path in paths if path[i] == token]
            generated.append(token)
            if token == stop:
                stopped = True
                break
            feed = dict(zip(cache_names, kv, strict=True))
            feed.update(
                input_ids=np.array([[token]], dtype=np.int64),
                position_ids=np.array([[length + i]], dtype=np.int64),
                attention_mask=np.ones((1, length + i + 1), dtype=np.int64),
            )
        return Generation(self.tokenizer.decode(generated), length, len(generated), stopped)

    def score(self, prompt: str, letters: str) -> Scores:
        feed = self._inputs(prompt)
        tokens = feed["input_ids"][0]
        logits = self.model.run(["logits"], feed)[0][0, -1]
        return Scores(
            tuple(float(logits[self.tokenizer.token_to_id(x)]) for x in letters), len(tokens)
        )
