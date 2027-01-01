"""Paired, local English routing evaluation. No answer or expectation enters routing."""

import json
from dataclasses import asdict
from pathlib import Path

from clarion_engine import ClarificationEngine
from clarion_engine.routing import Router, local_router

from .fetch import MINILM, MODEL, ROOT


def evaluate(router: Router, cases: list) -> list[dict]:
    engine = ClarificationEngine(router=router)
    rows = []
    for domain, text, action, target, reply, resolved in cases:
        initial = engine.evaluate(text)
        calls = initial.route.calls
        tokens = initial.route.tokens
        after = None
        if reply is not None and initial.action == "ask":
            after = engine.evaluate(text, reply=reply)
            calls += after.route.calls
            tokens += after.route.tokens
        exact = (initial.domain == domain or domain == "unknown") and (
            initial.action == action and initial.target == target
        )
        rows.append(
            dict(
                text=text,
                route=asdict(initial.route),
                action=initial.action,
                target=initial.target,
                after=after.target if after else None,
                route_ok=domain == initial.domain,
                correct=exact,
                wrong_draft=initial.action == "act" and not exact,
                answered=reply is not None
                and exact
                and after is not None
                and after.target == resolved,
                questions=initial.action == "ask",
                calls=calls,
                tokens=tokens,
            )
        )
    return rows


def summary(rows: list[dict]) -> dict:
    return dict(
        n=len(rows),
        **{
            k: sum(row[k] for row in rows)
            for k in (
                "route_ok",
                "correct",
                "wrong_draft",
                "answered",
                "questions",
                "calls",
                "tokens",
            )
        },
    )


def run() -> dict:
    cases = json.loads(Path(__file__).with_name("language_cases.json").read_text(encoding="utf8"))
    results = {}
    for name in ("rules", "smollm", "minilm", "hybrid"):
        router = local_router(name, ROOT)
        encoder = getattr(router, "fallback", router)
        rows = evaluate(router, cases)
        results[name] = dict(
            development=summary(rows[:32]),
            challenge=summary(rows[32:]),
            setup_calls=getattr(encoder, "setup_calls", 0),
            setup_tokens=getattr(encoder, "setup_tokens", 0),
            rows=rows,
        )
        print(name, results[name]["development"], results[name]["challenge"], flush=True)
    return dict(schema=1, models=[MODEL, MINILM], seed=None, results=results)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("artifacts/language.json"))
    output = parser.parse_args().output
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(run(), indent=2) + "\n", encoding="utf8", newline="\n")
