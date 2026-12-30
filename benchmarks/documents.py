"""Evaluate complete contingent policies against independent document-reporting worlds."""

import json
from dataclasses import asdict, dataclass
from itertools import product
from math import fsum
from pathlib import Path

from clarion_engine.sequential import Action, Policy, Source, solve

GRANTS = frozenset({"draft", "directory", "ask", "hold"})
TARGETS = ("regional", "finance", "other")
STRATEGIES = ("direct", "one_step", "sequential", "closed_set", "overtrust", "ask_only")


@dataclass(frozen=True)
class World:
    outside: float
    accuracy: float
    blank: float
    ask_cost: float
    wrong_cost: float

    def prior(self, closed: bool = False) -> tuple[float, ...]:
        u = 0.0 if closed else self.outside
        return (0.75 * (1 - u), 0.25 * (1 - u), u)

    def actions(self) -> tuple[Action, ...]:
        w = self.wrong_cost
        return (
            Action("regional", (0, w, w), "draft"),
            Action("finance", (w, 0, w), "draft"),
            Action("hold", (0.6, 0.6, 0), "hold"),
        )

    def sources(self, overtrust: bool = False) -> tuple[Source, ...]:
        # Directory sometimes misses. A third recipient may be confused with either.
        a = 0.99 if overtrust else self.accuracy
        b = self.blank
        return (
            Source(
                "lookup",
                ("regional", "finance", "miss"),
                ((0.8 * a, 0.8 * (1 - a), 0.2), (0.8 * (1 - a), 0.8 * a, 0.2), (0.4, 0.4, 0.2)),
                0.04,
                "directory",
            ),
            Source(
                "ask",
                (*TARGETS, "blank"),
                tuple(tuple(1 - b if i == j else 0.0 for j in range(3)) + (b,) for i in range(3)),
                self.ask_cost,
                "ask",
            ),
        )


def plan(w: World, strategy: str) -> Policy:
    if strategy not in STRATEGIES:
        raise ValueError("Unknown strategy")
    depth = {"direct": 0, "one_step": 1}.get(strategy, 2)
    grants = GRANTS - {"directory"} if strategy == "ask_only" else GRANTS
    return solve(
        w.prior(strategy == "closed_set"),
        w.actions(),
        w.sources(strategy == "overtrust"),
        grants,
        depth,
    )


def score(w: World, root: Policy) -> dict:
    """Integrate the true channel, even for a policy built from a wrong channel."""
    sources = {s.name: s for s in w.sources()}
    actions = {a.name: a for a in w.actions()}
    rows = []

    def visit(node: Policy | None, truth: int, mass: float, seen: tuple[str, ...]) -> None:
        if mass == 0:
            return
        if node is not None and node.branches:
            source = sources[node.name]
            if source.name in seen:
                raise ValueError("Repeated source")
            children = dict(node.branches)
            for label, p in zip(source.outcomes, source.channel[truth], strict=True):
                visit(children.get(label), truth, mass * p, seen + (node.name,))
            return
        name = node.name if node else "hold"
        cost = actions[name].losses[truth] + fsum(sources[key].cost for key in seen)
        rows.append(
            (
                mass,
                dict(
                    cost=cost,
                    questions="ask" in seen,
                    lookups="lookup" in seen,
                    correct=name == TARGETS[truth],
                    hold=name == "hold",
                    wrong=name != "hold" and name != TARGETS[truth],
                    unexpected=node is None,
                ),
            )
        )

    for i, p in enumerate(w.prior()):
        visit(root, i, p, ())
    return {key: fsum(m * r[key] for m, r in rows) for key in rows[0][1]}


def worlds() -> list[World]:
    return [
        World(*params)
        for params in product(
            (0.0, 0.1, 0.3), (0.55, 0.8, 0.98), (0.0, 0.5), (0.1, 0.35, 0.7), (1.0, 4.0)
        )
    ]


def experiment() -> dict:
    rows = []
    for w in worlds():
        runs = {}
        for strategy in STRATEGIES:
            tree = plan(w, strategy)
            metrics = score(w, tree)
            runs[strategy] = dict(
                first=tree.name,
                predicted=round(tree.risk, 12),
                **{k: round(v, 12) for k, v in metrics.items()},
            )
        rows.append(dict(world=asdict(w), policies=runs))
    summary = {}
    for strategy in STRATEGIES:
        summary[strategy] = {
            k: round(fsum(row["policies"][strategy][k] for row in rows) / len(rows), 8)
            for k in ("cost", "questions", "lookups", "correct", "wrong", "hold", "unexpected")
        }
    return dict(schema=1, worlds=len(rows), seed=None, summary=summary, rows=rows)


if __name__ == "__main__":
    result = experiment()
    Path("docs/results/documents.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(json.dumps(result["summary"], indent=2))
