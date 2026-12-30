"""Exact enumeration of video winners, private preferences and response branches."""

import argparse
import json
from dataclasses import asdict, dataclass
from itertools import product
from math import fsum, isfinite
from pathlib import Path

from clarion_engine.decision import Hypothesis, Matrix, Vector, normalize, validate

from .policies import METRICS, POLICIES, VIDEOS, State, decide


@dataclass(frozen=True)
class Config:
    prior: Vector = (1 / 3, 1 / 3, 1 / 3)
    ask: float = 0.1
    wrong: float = 1.0
    incomplete: float = 0.0
    noise: float = 0.0
    shared: float = 0.0
    omit_watch: bool = False

    def __post_init__(self) -> None:
        validate(self.prior)
        validate((self.shared, 1 - self.shared))
        validate((self.incomplete, self.noise, 1 - (self.incomplete + self.noise)))
        if len(self.prior) != 3 or (self.omit_watch and not any(self.prior[:2])):
            raise ValueError("Invalid metric support")
        if not all(isfinite(c) and c >= 0 for c in (self.ask, self.wrong)):
            raise ValueError("Invalid cost")

    def channel(self) -> Matrix:
        return tuple(
            tuple(
                1 - (self.incomplete + self.noise) if i == j else self.noise / 2 for j in range(3)
            )
            + (self.incomplete,)
            for i in range(3)
        )


def visible(winners: str, cfg: Config) -> State:
    prior = normalize(cfg.prior[:2] if cfg.omit_watch else cfg.prior)
    hypotheses = tuple(Hypothesis(METRICS[i], winners[i], p) for i, p in enumerate(prior))
    return State(winners, hypotheses, cfg.channel()[: len(prior)], cfg.wrong, cfg.ask)


def run(cfg: Config) -> dict:
    totals = {name: [] for name in POLICIES}
    trace = {}
    for triple in product(VIDEOS, repeat=3):
        w = "".join(triple)
        weight = (1 - cfg.shared) / 27 + (cfg.shared / 3 if len(set(w)) == 1 else 0)
        plans, diagnostics = decide(visible(w, cfg))
        trace[w] = {**diagnostics, "policies": {}}
        for name, plan in plans.items():
            errors = []
            for truth, row in enumerate(cfg.channel()):
                if plan.ask:
                    error = fsum(
                        prob for prob, a in zip(row, plan.after_reply, strict=True) if a != w[truth]
                    )
                else:
                    error = float(plan.direct != w[truth])
                errors.append(error)
                totals[name].append((weight * cfg.prior[truth], error, int(plan.ask)))
            trace[w]["policies"][name] = {**asdict(plan), "error_by_intent": errors}
    summary = {}
    for name, rows in totals.items():
        error = fsum(p * e for p, e, _ in rows)
        questions = fsum(p * q for p, _, q in rows)
        cost = error * cfg.wrong + questions * cfg.ask
        summary[name] = dict(
            success=1 - error,
            questions_per_task=questions,
            incorrect_rate=error,
            expected_cost=cost,
            expected_utility=-cost,
            incorrect_cases=sum(e for _, e, _ in rows) if not cfg.incomplete + cfg.noise else None,
            question_cases=sum(q for _, _, q in rows),
        )
    return {
        "config": asdict(cfg),
        "scenarios": len(next(iter(totals.values()))),
        "summary": summary,
        "trace": trace,
    }


def generate(config: Path, output: Path) -> None:
    cases = json.loads(config.read_text(encoding="utf8"))
    runs = {name: run(Config(**params)) for name, params in cases.items()}
    # Avoid platform-specific last-bit differences in libm.log2 in the trace.
    for result in runs.values():
        for row in result["trace"].values():
            row["gain_bits"] = round(row["gain_bits"], 12)
    report = dict(
        schema=1,
        seed=None,
        model_calls=0,
        tokens=0,
        policies=POLICIES,
        metrics=METRICS,
        replies=(*METRICS, "incomplete"),
        runs=runs,
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "video.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
    lines = [
        "# Video selection",
        "",
        "Run `python -m benchmarks.video` from the repository root. "
        "[Full configuration, plans and errors](video.json).",
        "",
        "Each setting enumerates 81 tasks. Rates use probability weights. "
        "Counts ignore weights. A dash indicates stochastic replies. "
        "Utility equals negative expected cost. See [analysis](analysis.md).",
        "",
        "| Setting | Policy | Success | Asks/task | Raw asks | Raw errors | Cost | Utility |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, result in runs.items():
        for policy, s in result["summary"].items():
            raw = s["incorrect_cases"]
            lines.append(
                f"| {name} | {policy} | {s['success']:.2%} | "
                f"{s['questions_per_task']:.4f} | {s['question_cases']} | "
                f"{int(raw) if raw is not None else '-'} | "
                f"{s['expected_cost']:.4f} | {s['expected_utility']:.4f} |"
            )
    (output / "video.md").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("settings.json"))
    parser.add_argument("--output", type=Path, default=Path("docs/results"))
    args = parser.parse_args()
    generate(args.config, args.output)
