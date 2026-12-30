"""Compare one-step questions with explicit observation models."""

from collections.abc import Sequence
from dataclasses import dataclass

from .decision import Matrix, information


@dataclass(frozen=True)
class Question:
    key: str
    text: str
    channel: Matrix
    cost: float


@dataclass(frozen=True)
class Value:
    question: Question
    bits: float
    net: float


def ranked(
    p: Sequence[float],
    losses: Matrix,
    candidates: Sequence[Question],
    objective: str = "utility",
    asked: frozenset[str] = frozenset(),
) -> list[Value]:
    if objective not in ("utility", "gain"):
        raise ValueError("Unknown criterion")
    values = []
    seen = set()
    for q in candidates:
        if not q.text.strip() or not q.key.strip() or q.key in seen:
            raise ValueError("Question IDs must be unique and text must be nonempty")
        seen.add(q.key)
        if q.key in asked:
            continue
        info = information(p, losses, q.channel)
        values.append(Value(q, info.gain_bits, info.net_value(q.cost)))
    return sorted(values, key=lambda v: v.net if objective == "utility" else v.bits, reverse=True)
