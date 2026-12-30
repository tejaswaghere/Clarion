"""Bounded Bayesian planning for conditionally independent, single-use observations."""

from dataclasses import dataclass
from math import fsum, isclose, isfinite

from .decision import Matrix, Vector, information, minimum_risk, validate


@dataclass(frozen=True)
class Action:
    name: str
    losses: Vector
    permission: str


@dataclass(frozen=True)
class Source:
    name: str
    outcomes: tuple[str, ...]
    channel: Matrix
    cost: float
    permission: str


@dataclass(frozen=True)
class Policy:
    """A precomputed contingent plan. A leaf never grants execution rights."""

    name: str
    belief: Vector
    risk: float
    branches: tuple[tuple[str, "Policy"], ...] = ()

    def observe(self, outcome: str) -> "Policy":
        for key, child in self.branches:
            if key == outcome:
                return child
        raise ValueError("Unexpected or zero-probability outcome. Stop and replan.")


def solve(
    prior: Vector,
    actions: tuple[Action, ...],
    sources: tuple[Source, ...],
    grants: frozenset[str],
    budget: int = 2,
) -> Policy:
    """Minimize expected acquisition and terminal loss, preferring stop on ties.

    Source likelihoods must be independent given the true hypothesis. The caller
    supplies grants separately from observations. Search is exact up to budget.
    """
    validate(prior)
    if type(budget) is not int or not 0 <= budget <= 3:
        raise ValueError("Budget must be between zero and three")
    items = (*actions, *sources)
    if len({x.name for x in items}) != len(items) or any(
        not x.name.strip() or not x.permission.strip() for x in items
    ):
        raise ValueError("Expected distinct names and explicit permissions")
    if not isinstance(grants, frozenset):
        raise ValueError("Supply an immutable set of grants")
    eligible = tuple(a for a in actions if a.permission in grants)
    if not eligible:
        raise PermissionError("No permitted terminal action")
    losses = tuple(a.losses for a in eligible)
    for s in sources:
        if (
            not isfinite(s.cost)
            or s.cost < 0
            or len(s.channel) != len(prior)
            or len(set(s.outcomes)) != len(s.outcomes)
            or any(not k.strip() for k in s.outcomes)
            or any(len(row) != len(s.outcomes) for row in s.channel)
        ):
            raise ValueError("Invalid acquisition model")
        for row in s.channel:
            validate(row)

    def search(p: Vector, available: tuple[Source, ...], remaining: int) -> Policy:
        action, risk = minimum_risk(p, losses)
        best = Policy(eligible[action].name, p, risk)
        if not remaining or not risk:
            return best
        for index, source in enumerate(available):
            if source.cost >= best.risk:
                continue
            model = information(p, losses, source.channel)
            rest = available[:index] + available[index + 1 :]
            branches = []
            terms = [source.cost]
            for label, observation in zip(source.outcomes, model.replies, strict=True):
                if observation is None:
                    continue
                child = search(observation.posterior, rest, remaining - 1)
                branches.append((label, child))
                terms.append(observation.probability * child.risk)
            value = fsum(terms)
            if value < best.risk and not isclose(value, best.risk, rel_tol=1e-14):
                best = Policy(source.name, p, value, tuple(branches))
        return best

    return search(prior, tuple(s for s in sources if s.permission in grants), budget)
