"""Paired benchmark, recording and replay of deterministic episodes."""

import argparse
import json
from math import fsum
from pathlib import Path

from clarion_engine.providers import Provider, SmolLM, infer
from clarion_engine.workflow import POLICIES

from .fetch import MODEL, ROOT
from .scenarios import suite
from .simulator import simulate


def summarize(rows: list[dict]) -> dict:
    return {
        key: round(fsum(row[key] for row in rows), 6)
        for key in (
            "correct",
            "completed",
            "wrong",
            "questions",
            "lookups",
            "work",
            "before_ask",
            "wasted",
            "cost",
        )
    }


def generate(output: Path, provider: Provider | None = None) -> None:
    cases = suite()
    output.mkdir(parents=True, exist_ok=True)
    policies = (*POLICIES, "restart") if provider is None else ("model_direct", "model_utility")
    results = {}
    tokens = 0
    beliefs = {}
    for case in cases:
        if provider is not None:
            belief, score = infer(provider, case.request)
            tokens += score.prompt_tokens
            beliefs[case.name] = belief
    lines = [
        "# Stateful simulation totals",
        "",
        f"{len(cases)} paired cases per policy. See [protocol](workflows-notes.md).",
        "",
        "| Policy | Correct | Completed | Wrong | Questions | "
        "Lookups | Work | Before ask | Wasted | Cost |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in policies:
        base = "progressive" if policy == "restart" else policy.removeprefix("model_")
        rows = [
            simulate(c, base, restart=policy == "restart", belief=beliefs.get(c.name))
            for c in cases
        ]
        metrics = summarize(rows)
        results[policy] = dict(totals=metrics, episodes=rows)
        lines.append("| " + policy + " | " + " | ".join(f"{v:g}" for v in metrics.values()) + " |")
    name = "model" if provider else "workflows"
    report = dict(
        schema=1,
        cases=len(cases),
        seed=None,
        model=MODEL if provider else None,
        calls=len(beliefs),
        prompt_tokens=tokens,
        completion_tokens=0,
        priors={k: v.prior for k, v in beliefs.items()},
        results=results,
    )
    (output / f"{name}.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
    (output / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/results"))
    parser.add_argument("--model", action="store_true")
    args = parser.parse_args()
    generate(args.output, SmolLM(ROOT) if args.model else None)
