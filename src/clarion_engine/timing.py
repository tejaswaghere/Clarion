"""Choose when to ask and whether to use idle time for a reversible draft."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal


@dataclass(frozen=True)
class Timing:
    shared: float
    delay: float
    draft: float
    resolves: float
    correction: float
    interruption: float
    waste_price: float
    allow_provisional: bool = False

    def __post_init__(self) -> None:
        for value in (
            self.shared,
            self.delay,
            self.draft,
            self.interruption,
            self.waste_price,
            self.resolves,
            self.correction,
        ):
            if type(value) not in (int, float) or not isfinite(value) or value < 0:
                raise ValueError("Expected finite nonnegative timing parameters")
        if self.resolves > 1 or self.correction > 1 or type(self.allow_provisional) is not bool:
            raise ValueError("Invalid probability or provisional permission")


@dataclass(frozen=True)
class Schedule:
    ask: Literal["early", "defer"]
    provisional: bool

    def __post_init__(self) -> None:
        if self.ask not in ("early", "defer") or type(self.provisional) is not bool:
            raise ValueError("Invalid schedule")


def expected_cost(t: Timing, plan: Schedule) -> float:
    """Time-equivalent expected cost. A pending answer cannot interrupt a running draft."""
    if plan.provisional and not t.allow_provisional:
        raise PermissionError("A provisional draft needs explicit permission")
    early = plan.ask == "early"
    wait = max(0.0, t.delay - t.shared) if early else t.delay
    unanswered = 1 - t.resolves
    questions = 1.0 if early else unanswered
    cost = t.shared + t.draft + questions * t.interruption + unanswered * wait
    if plan.provisional and wait > 0:
        # Correct drafts save overlap. Corrections require a complete replacement.
        saving = min(wait, t.draft) - t.correction * t.draft * (1 + t.waste_price)
        cost -= unanswered * saving
    return cost


def schedule(t: Timing) -> Schedule:
    """Ties prefer waiting for evidence, then avoiding speculative work."""
    options = [
        Schedule(when, draft)
        for draft in (False, True)
        for when in ("defer", "early")
        if not draft or t.allow_provisional
    ]
    return min(options, key=lambda p: expected_cost(t, p))
