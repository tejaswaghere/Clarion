"""Local CLI. Reads public requests or saved traces. Never invokes real tools."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .planning import reusable
from .sequential import Action, Policy, Source, solve
from .workflow import POLICIES, Request, choose


def parse(raw: dict) -> Request:
    data = dict(raw)
    for field in ("options", "targets", "prior", "grants"):
        values = data.get(field, []) if field == "grants" else data[field]
        if not isinstance(values, list):
            raise ValueError(f"{field} must be an array")
        data[field] = frozenset(values) if field == "grants" else tuple(values)
    return Request(**data)


def evaluate(request: Request, policy: str) -> dict:
    decision = choose(request, policy)
    shared = (
        ()
        if request.gate()
        else reusable((request.plan(t) for t in request.targets), request.grants)
    )
    return dict(schema=1, choice=asdict(decision), shared=[asdict(s) for s in shared])


def contingent(raw: dict, observations: list[str]) -> Policy:
    """Read a finite observation model. Outcomes can only select existing branches."""
    if not isinstance(raw["grants"], list):
        raise ValueError("Expected a grant list")
    actions = tuple(Action(a["name"], tuple(a["losses"]), a["permission"]) for a in raw["actions"])
    sources = tuple(
        Source(
            s["name"],
            tuple(s["outcomes"]),
            tuple(map(tuple, s["channel"])),
            s["cost"],
            s["permission"],
        )
        for s in raw["sources"]
    )
    policy = solve(tuple(raw["prior"]), actions, sources, frozenset(raw["grants"]), raw["budget"])
    for item in observations:
        source, separator, outcome = item.partition("=")
        if not separator or policy.name != source:
            raise ValueError("Observation does not match the next source")
        policy = policy.observe(outcome)
    return policy


def main() -> None:
    parser = argparse.ArgumentParser(prog="clarion")
    commands = parser.add_subparsers(required=True, dest="command")
    ask = commands.add_parser("ask", help="Assess a short English draft request")
    ask.add_argument("request")
    ask.add_argument("--reply")
    ask.add_argument("--router", choices=("rules", "minilm", "hybrid", "smollm"), default="rules")
    ask.add_argument("--cache", type=Path, default=Path(".cache/research"))
    analyze = commands.add_parser("analyze")
    analyze.add_argument("input", type=Path)
    analyze.add_argument("--policy", choices=POLICIES, default="progressive")
    plan = commands.add_parser("plan", help="Plan with noisy observations and a finite budget")
    plan.add_argument("input", type=Path)
    plan.add_argument("--observe", action="append", default=[], metavar="SOURCE=OUTCOME")
    replay = commands.add_parser("replay")
    replay.add_argument("input", type=Path)
    replay.add_argument("case")
    replay.add_argument("--policy", default="progressive")
    args = parser.parse_args()
    try:
        if args.command == "ask":
            from .engine import ClarificationEngine
            from .routing import local_router

            engine = ClarificationEngine(router=local_router(args.router, args.cache))
            assessment = engine.evaluate(args.request, reply=args.reply)
            print(json.dumps(dict(schema=1, **asdict(assessment)), indent=2, allow_nan=False))
            return
        raw = json.loads(args.input.read_text(encoding="utf8"))
        if args.command == "analyze":
            out = evaluate(parse(raw), args.policy)
        elif args.command == "plan":
            out = dict(schema=1, policy=asdict(contingent(raw, args.observe)))
        else:
            if raw["schema"] != 1:
                raise ValueError("Unsupported trace version")
            episodes = raw["results"][args.policy]["episodes"]
            out = next((row for row in episodes if row["case"] == args.case), None)
            if out is None:
                raise ValueError("Unknown scenario")
        print(json.dumps(out, indent=2, allow_nan=False))
    except (ImportError, AttributeError, KeyError, ValueError, TypeError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
