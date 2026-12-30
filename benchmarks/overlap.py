"""Paired timing experiment with an event simulator independent of the planning formula."""

import argparse
import json
from dataclasses import asdict, replace
from itertools import product
from math import fsum
from pathlib import Path

from clarion_engine.timing import Schedule, Timing, expected_cost, schedule

from .reporting import AUDIENCES, GRANTS, Desk


def plans(t: Timing) -> dict[str, Schedule]:
    timing_only = schedule(replace(t, allow_provisional=False))
    separate = timing_only
    if t.allow_provisional:
        separate = min(
            (timing_only, replace(timing_only, provisional=True)),
            key=lambda policy: expected_cost(t, policy),
        )
    return {
        "early": Schedule("early", False),
        "defer": Schedule("defer", False),
        "timing_only": timing_only,
        "separate": separate,
        "ignore_corrections": schedule(replace(t, correction=0.0)),
        "joint": schedule(t),
    }


def rollout(t: Timing, plan: Schedule, resolved: bool, corrected: bool) -> dict:
    """Hidden outcomes are used only here. No tool effects leave the synthetic desk."""
    if plan.provisional and not t.allow_provisional:
        raise PermissionError("Provisional draft not authorized")
    desk = Desk()
    audience = "finance" if corrected else "regional"
    asked = plan.ask == "early" or not resolved
    reply = t.delay if plan.ask == "early" else t.shared + t.delay
    desk.prepare(AUDIENCES, "common", 1, GRANTS)
    now = t.shared
    ready = now if resolved else reply
    tentative = plan.provisional and now < ready
    if tentative:
        desk.prepare(("regional",), "common", 1, GRANTS)
        now += t.draft
    now = max(now, ready)
    desk.prepare((audience,), "common", 1, GRANTS)
    draws = sum(e["event"] == "render" for e in desk.events)
    if not tentative or draws > 1:
        now += t.draft
    wasted = (draws - 1) * t.draft
    if desk.cache["render"][1] != ("Sales", audience, 100):
        raise AssertionError("Stale final draft")
    return dict(
        latency=now,
        questions=int(asked),
        provisional=int(tentative),
        replacements=draws - 1,
        wasted=wasted,
        cost=now + asked * t.interruption + wasted * t.waste_price,
        events=desk.events,
    )


def measure(t: Timing, plan: Schedule) -> dict:
    outcomes = []
    for resolved, corrected in product((True, False), repeat=2):
        prob = (t.resolves if resolved else 1 - t.resolves) * (
            t.correction if corrected else 1 - t.correction
        )
        if prob:
            outcomes.append((prob, rollout(t, plan, resolved, corrected)))
    return {
        key: fsum(prob * row[key] for prob, row in outcomes)
        for key in ("latency", "questions", "provisional", "replacements", "wasted", "cost")
    }


def grid() -> list[Timing]:
    return [
        Timing(*params)
        for params in product(
            (1, 4),
            (2, 6),
            (2, 5),
            (0.0, 0.25, 0.75),
            (0.0, 0.25, 0.75),
            (1, 4),
            (0.0, 1.0),
            (False, True),
        )
    ]


def experiment() -> dict:
    rows = []
    for t in grid():
        runs = {}
        memo = {}
        for name, p in plans(t).items():
            if p not in memo:
                memo[p] = measure(t, p)
            runs[name] = dict(schedule=asdict(p), **memo[p])
        rows.append(dict(context=asdict(t), runs=runs))
    summary = {}
    for allowed in (False, True):
        group = [row["runs"] for row in rows if row["context"]["allow_provisional"] == allowed]
        means = {}
        for name in group[0]:
            means[name] = {
                key: round(fsum(r[name][key] for r in group) / len(group), 8)
                for key in group[0][name]
                if key != "schedule"
            }
            means[name]["worse_than_joint"] = sum(
                r[name]["cost"] > r["joint"]["cost"] + 1e-10 for r in group
            )
        summary["permitted" if allowed else "restricted"] = dict(settings=len(group), means=means)
    return dict(schema=1, seed=None, summary=summary, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/results/overlap.json"))
    output = parser.parse_args().output
    result = experiment()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, separators=(",", ":")) + "\n", encoding="utf8", newline="\n"
    )
    print(json.dumps(result["summary"], indent=2))
