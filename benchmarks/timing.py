"""Exact two-branch rollouts and a small cost-sensitive decision tree."""

import json
from dataclasses import asdict, dataclass
from itertools import product
from math import fsum
from pathlib import Path


@dataclass(frozen=True)
class Context:
    shared: int
    delay: int
    resolves: float
    price: float

    def costs(self) -> tuple[float, float]:
        # Early asks in parallel. Late may learn the answer from the common work.
        early = max(self.shared, self.delay) + self.price
        late = self.shared + (1 - self.resolves) * (self.delay + self.price)
        return early, late

    def features(self) -> tuple:
        return self.shared, self.delay, self.resolves, self.price

    def exact(self) -> int:
        return int(self.resolves * (self.delay + self.price) > min(self.shared, self.delay))


@dataclass(frozen=True)
class Tree:
    decision: int
    feature: int = -1
    threshold: float = 0.0
    children: tuple = ()

    def predict(self, c: Context) -> int:
        if not self.children:
            return self.decision
        return self.children[int(c.features()[self.feature] > self.threshold)].predict(c)


def leaf(rows: list[Context]) -> tuple[float, int]:
    return min((fsum(c.costs()[i] for c in rows), i) for i in (0, 1))


def train(rows: list[Context], depth: int) -> Tree:
    loss, label = leaf(rows)
    best = Tree(label)
    if depth == 0:
        return best
    split = None
    for j in range(4):
        for threshold in sorted({c.features()[j] for c in rows})[:-1]:
            left = [c for c in rows if c.features()[j] <= threshold]
            right = [c for c in rows if c.features()[j] > threshold]
            value = leaf(left)[0] + leaf(right)[0]
            if value < loss - 1e-10:
                loss = value
                split = j, threshold, left, right
    if split:
        j, threshold, left, right = split
        best = Tree(label, j, threshold, (train(left, depth - 1), train(right, depth - 1)))
    return best


def grid(depths: tuple[int, ...]) -> list[Context]:
    return [
        Context(*x)
        for x in product(depths, (1, 3, 6, 10), (0, 0.25, 0.5, 0.75, 1), (1.0, 4.0, 8.0))
    ]


def measure(rows: list[Context], policy) -> dict:
    decisions = [policy(c) for c in rows]
    costs = [c.costs()[d] for c, d in zip(rows, decisions, strict=True)]
    regret = fsum(v - min(c.costs()) for v, c in zip(costs, rows, strict=True))
    return dict(
        mean_cost=fsum(costs) / len(rows),
        mean_regret=regret / len(rows),
        questions=fsum(1 - c.resolves * d for c, d in zip(rows, decisions, strict=True))
        / len(rows),
        deferred=sum(decisions),
    )


def experiment() -> dict:
    groups = {"train": (1, 3, 5, 7, 9), "validation": (2, 8), "test": (4, 6, 10)}
    train_rows, valid, test = map(grid, groups.values())
    candidates = {d: train(train_rows, d) for d in (1, 2, 3, 4, 5, 6)}
    scores = {str(d): measure(valid, t.predict)["mean_cost"] for d, t in candidates.items()}
    depth = int(min(scores, key=scores.get))
    policies = {
        "early": lambda c: 0,
        "defer": lambda c: 1,
        "exact": Context.exact,
        "tree": candidates[depth].predict,
    }
    return dict(
        schema=1,
        depth_groups=groups,
        validation=scores,
        selected_depth=depth,
        tree=asdict(candidates[depth]),
        test_size=len(test),
        test={k: measure(test, f) for k, f in policies.items()},
    )


if __name__ == "__main__":
    report = experiment()
    print(report["test"])
    Path("docs/results/timing.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
