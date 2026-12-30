"""Closed-vocabulary JSON generation. Model text is never executed."""

import argparse
import json
from dataclasses import asdict
from itertools import combinations
from pathlib import Path

from clarion_engine.providers import SmolLM, parse_intents

from .calibration import TASKS
from .fetch import MODEL, ROOT


def prompt(text: str, options: tuple[str, ...]) -> str:
    return (
        "List all plausible interpretations of this request. "
        "Return only a JSON array containing one or more exact labels from "
        + json.dumps(options)
        + ". No explanation. Request: "
        + text
    )


def run(provider, constrained: bool = False) -> dict:
    rows = []
    for domain, (options, templates) in TASKS.items():
        prefix = "Schedule a meeting with " if domain == "calendar" else "Pick the video with the "
        ambiguous = "Rahul" if domain == "calendar" else "best performance"
        cases = [(prefix + ambiguous, options)]
        cases.extend((prefix + phrase, (options[i],)) for i, phrase in enumerate(templates[2]))
        for text, expected in cases:
            allowed = (
                [
                    json.dumps(group)
                    for n in range(1, len(options) + 1)
                    for group in combinations(options, n)
                ]
                if constrained
                else None
            )
            output = provider.generate(prompt(text, options), allowed=allowed)
            try:
                labels = parse_intents(output.text, options) if output.stopped else ()
            except ValueError:
                labels = ()
            rows.append(
                dict(
                    instruction=text,
                    **asdict(output),
                    parsed=labels,
                    expected=expected,
                    exact=set(labels) == set(expected),
                    recall=len(set(labels) & set(expected)) / len(expected),
                )
            )
    return dict(
        schema=1,
        model=MODEL,
        calls=len(rows),
        valid=sum(bool(r["parsed"]) for r in rows),
        exact=sum(r["exact"] for r in rows),
        recall=sum(r["recall"] for r in rows) / len(rows),
        prompt_tokens=sum(r["prompt_tokens"] for r in rows),
        completion_tokens=sum(r["completion_tokens"] for r in rows),
        rows=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--constrained", action="store_true")
    constrained = parser.parse_args().constrained
    report = run(SmolLM(ROOT), constrained)
    name = "constrained" if constrained else "generation"
    print({k: v for k, v in report.items() if k != "rows"})
    Path(f"docs/results/{name}.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
