"""Local CLI. Reads public requests or saved traces. Never invokes real tools."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .planning import reusable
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


def main() -> None:
    parser = argparse.ArgumentParser(prog="clarion")
    commands = parser.add_subparsers(required=True, dest="command")
    analyze = commands.add_parser("analyze")
    analyze.add_argument("input", type=Path)
    analyze.add_argument("--policy", choices=POLICIES, default="progressive")
    replay = commands.add_parser("replay")
    replay.add_argument("input", type=Path)
    replay.add_argument("case")
    replay.add_argument("--policy", default="progressive")
    args = parser.parse_args()
    try:
        raw = json.loads(args.input.read_text(encoding="utf8"))
        if args.command == "analyze":
            out = evaluate(parse(raw), args.policy)
        else:
            if raw["schema"] != 1:
                raise ValueError("Unsupported trace version")
            episodes = raw["results"][args.policy]["episodes"]
            out = next((row for row in episodes if row["case"] == args.case), None)
            if out is None:
                raise ValueError("Unknown scenario")
        print(json.dumps(out, indent=2, allow_nan=False))
    except (AttributeError, KeyError, ValueError, TypeError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
