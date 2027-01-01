"""Exact online monitoring with selective feedback on the synthetic report desk."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass, replace
from functools import cache
from itertools import product
from math import fsum
from pathlib import Path

from clarion_engine.timing import Schedule, Timing, schedule

from .overlap import grid, measure

RATES = (0.25, 0.75)
AUDITS = (0.0, 0.1, 0.25, 1.0)
HORIZON = 64


@dataclass(frozen=True)
class Monitor:
    high: bool
    evidence: int = 0

    def update(self, correction: bool | None) -> "Monitor":
        """Only an observed mismatch or match can move the counter."""
        if correction is None:
            return self
        if type(correction) is not bool:
            raise ValueError("Expected a match, mismatch or missing label")
        count = max(0, self.evidence + (1 if correction != self.high else -1))
        return Monitor(not self.high) if count == 4 else Monitor(self.high, count)

    def choose(self, public: Timing) -> Schedule:
        return schedule(replace(public, correction=RATES[self.high]))


@cache
def score(t: Timing, plan: Schedule) -> tuple[float, float]:
    result = measure(t, plan)
    return result["cost"], result["provisional"]


def transition(t: Timing, state: Monitor, audit: float) -> tuple[float, float, dict]:
    """Evaluator uses hidden rates only after the monitor commits to a schedule."""
    if not 0 <= audit <= 1:
        raise ValueError("Invalid audit probability")
    plan = state.choose(replace(t, correction=0))
    cost, attempt = score(t, plan)
    extra = (1 - attempt) * audit
    observed = attempt + extra
    outcomes = {
        None: (1 - attempt) * (1 - audit),
        True: observed * t.correction,
        False: observed * (1 - t.correction),
    }
    probabilities = defaultdict(float)
    for label, p in outcomes.items():
        if p:
            probabilities[state.update(label)] += p
    return cost, extra, dict(probabilities)


def trace(t: Timing, high: bool, audit: float, horizon: int = HORIZON) -> dict:
    if t.correction not in RATES or type(high) is not bool or horizon < 1:
        raise ValueError("Expected two regimes and a positive horizon")
    start = Monitor(high)
    weights = {start: 1.0}
    kernel = {}
    cost = audits = mistakes = switches = 0.0
    for _ in range(horizon):
        following = defaultdict(float)
        for state, weight in weights.items():
            if state not in kernel:
                kernel[state] = transition(t, state, audit)
            loss, extra, branches = kernel[state]
            cost += weight * loss
            audits += weight * extra
            mistakes += weight * (RATES[state.high] != t.correction)
            for target, probability in branches.items():
                following[target] += weight * probability
                switches += weight * probability * (target.high != state.high)
        weights = following
    return dict(
        cost=cost / horizon,
        audits=audits / horizon,
        wrong_regime=mistakes / horizon,
        switches=switches,
        final_wrong=fsum(w for s, w in weights.items() if RATES[s.high] != t.correction),
    )


def experiment() -> dict:
    rows = []
    for past, current in product(RATES, repeat=2):
        settings = [t for t in grid() if t.allow_provisional and t.correction == current]
        high = past == RATES[1]

        count = len(settings)

        def mean(values, n=count):
            return round(fsum(values) / n, 8)

        oracle = mean(score(t, schedule(t))[0] for t in settings)
        timing = mean(score(t, schedule(replace(t, allow_provisional=False)))[0] for t in settings)
        frozen = mean(score(t, Monitor(high).choose(replace(t, correction=0)))[0] for t in settings)
        for audit in AUDITS:
            results = [trace(t, high, audit) for t in settings]
            metrics = {k: mean(r[k] for r in results) for k in results[0]}
            if audit == 0:
                baseline = metrics["cost"]
            threshold = (
                round((baseline - metrics["cost"]) / metrics["audits"], 8)
                if metrics["audits"]
                else None
            )
            rows.append(
                dict(
                    past=past,
                    current=current,
                    audit=audit,
                    n=len(settings),
                    break_even=threshold,
                    frozen=frozen,
                    timing=timing,
                    oracle=oracle,
                    **metrics,
                )
            )
    return dict(schema=1, horizon=HORIZON, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("artifacts/feedback.json"))
    dest = parser.parse_args().output
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(experiment(), indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
