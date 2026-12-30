"""Policies compile an observable state into a decision and a reply strategy."""

from dataclasses import dataclass
from math import isclose

from clarion_engine.decision import (
    Hypothesis,
    Matrix,
    aggregate,
    disagreement,
    information,
    minimum_risk,
)

METRICS = ("views", "shares", "watch_time")
VIDEOS = "ABC"
POLICIES = {
    "views": "Always select the views winner.",
    "majority": "Select the most frequent winner, breaking ties by views.",
    "always": "Always ask for the metric.",
    "two": "Ask if views and shares differ, otherwise take views.",
    "all": "Ask if any winners differ, otherwise take views.",
    "gain": "Ask for positive expected intent information gain.",
    "utility": "Ask for positive net EVSI. Act on ties.",
}


@dataclass(frozen=True)
class State:
    winners: str
    hypotheses: tuple[Hypothesis, ...]
    channel: Matrix
    wrong_cost: float
    ask_cost: float


@dataclass(frozen=True)
class Plan:
    ask: bool
    direct: str
    after_reply: tuple[str, ...]


def decide(state: State) -> tuple[dict[str, Plan], dict[str, float]]:
    """Choose all strategies before the simulator sees a hidden intent."""
    w = state.winners
    mass = aggregate(state.hypotheses)
    p = tuple(h.probability for h in state.hypotheses)
    losses = tuple(
        tuple(0.0 if h.action == a else state.wrong_cost for h in state.hypotheses) for a in VIDEOS
    )
    action, risk = minimum_risk(p, losses)
    direct = VIDEOS[action]
    info = information(p, losses, state.channel)
    # Explicit metric replies can restore an omitted hypothesis. A blank cannot.
    answers = tuple(
        VIDEOS[r.action] if r else fallback
        for r, fallback in zip(info.replies, w + direct, strict=True)
    )
    majority = max(w, key=w.count)
    net = info.net_value(state.ask_cost)
    plans = {
        "views": Plan(False, w[0], answers),
        "majority": Plan(False, majority, answers),
        "always": Plan(True, direct, answers),
        "two": Plan(w[0] != w[1], w[0], answers),
        "all": Plan(len(set(w)) > 1, w[0], answers),
        "gain": Plan(info.gain_bits > 1e-12, direct, answers),
        "utility": Plan(
            net > 0 and not isclose(info.evsi, state.ask_cost, rel_tol=1e-12), direct, answers
        ),
    }
    return plans, {
        "risk": risk,
        "evsi": info.evsi,
        "gain_bits": info.gain_bits,
        "disagreement": disagreement(tuple(mass.values())),
    }
