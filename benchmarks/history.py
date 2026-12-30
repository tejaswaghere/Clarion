"""Integrate finite histories exactly, with the actual probabilities hidden from estimators."""

import argparse
import json
from dataclasses import dataclass, replace
from math import comb, fsum
from pathlib import Path

from clarion_engine.timing import Schedule, Timing, schedule

from .overlap import grid, measure

SIZES = (1, 4, 16, 64)
METHODS = ("timing_only", "empirical", "smoothed")


@dataclass(frozen=True)
class History:
    trials: int
    corrections: int

    def __post_init__(self) -> None:
        if (
            type(self.trials) is not int
            or type(self.corrections) is not int
            or (self.trials < 1 or not 0 <= self.corrections <= self.trials)
        ):
            raise ValueError("Invalid correction counts")


def estimate(history: History, method: str) -> float:
    """Posterior mean under Beta(1,1), or the raw correction frequency."""
    if method == "empirical":
        return history.corrections / history.trials
    if method == "smoothed":
        return (history.corrections + 1) / (history.trials + 2)
    raise ValueError("Unknown estimator")


def probabilities(n: int, r: float) -> tuple[float, ...]:
    return tuple(comb(n, k) * r**k * (1 - r) ** (n - k) for k in range(n + 1))


def select(public: Timing, history: History, method: str) -> Schedule:
    if method == "timing_only":
        return schedule(replace(public, allow_provisional=False))
    return schedule(replace(public, correction=estimate(history, method)))


def evaluate(t: Timing, sizes: tuple[int, ...], history_rate: float | None = None) -> list[dict]:
    # Never send the private rate to the history policy.
    public = replace(t, correction=0.0)
    oracle = schedule(t)
    outcomes = {oracle: measure(t, oracle)}
    rows = []
    for n in sizes:
        weights = probabilities(n, t.correction if history_rate is None else history_rate)
        for method in METHODS:
            predictions = []
            for k, weight in enumerate(weights):
                if not weight:
                    continue
                plan = select(public, History(n, k), method)
                if plan not in outcomes:
                    outcomes[plan] = measure(t, plan)
                predictions.append((weight, outcomes[plan]))
            metrics = {
                key: fsum(w * result[key] for w, result in predictions)
                for key in ("cost", "questions", "replacements", "latency")
            }
            rows.append(
                dict(
                    n=n,
                    method=method,
                    rate=t.correction,
                    regret=metrics["cost"] - outcomes[oracle]["cost"],
                    **metrics,
                )
            )
    return rows


def aggregate(rows: list[dict]) -> dict:
    return {
        key: round(fsum(row[key] for row in rows) / len(rows), 8)
        for key in ("cost", "regret", "latency", "questions", "replacements")
    }


def experiment() -> dict:
    settings = [t for t in grid() if t.allow_provisional]
    rows = [row for t in settings for row in evaluate(t, SIZES)]
    summaries = []
    for n in SIZES:
        for method in METHODS:
            group = [row for row in rows if row["n"] == n and row["method"] == method]
            by_rate = {
                str(rate): aggregate([row for row in group if row["rate"] == rate])
                for rate in sorted({t.correction for t in settings})
            }
            summaries.append(dict(n=n, method=method, mean=aggregate(group), by_rate=by_rate))
    drift = []
    for historical, current in ((0.25, 0.75), (0.75, 0.25)):
        shifted = [
            row
            for t in settings
            if t.correction == current
            for row in evaluate(t, SIZES, historical)
        ]
        for n in SIZES:
            for method in METHODS:
                subset = [r for r in shifted if r["n"] == n and r["method"] == method]
                drift.append(
                    dict(
                        historical=historical,
                        current=current,
                        n=n,
                        method=method,
                        settings=len(subset),
                        mean=aggregate(subset),
                    )
                )
    return dict(schema=1, settings=len(settings), seed=None, summaries=summaries, drift=drift)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/results/history.json"))
    output = parser.parse_args().output
    result = experiment()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    for row in result["summaries"]:
        print(row["n"], row["method"], row["mean"], [g["cost"] for g in row["by_rate"].values()])
