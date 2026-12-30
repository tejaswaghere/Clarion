"""Finite Bayesian decisions. Matrix rows are actions, columns are hypotheses."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import fsum, isclose, isfinite, log2

Vector = tuple[float, ...]
Matrix = tuple[Vector, ...]


def normalize(weights: Sequence[float]) -> Vector:
    """Scale before adding to avoid overflow on large finite weights."""
    if not weights or any(not isfinite(w) or w < 0 for w in weights):
        raise ValueError("Expected nonempty, finite, nonnegative weights")
    peak = max(weights)
    if peak == 0:
        raise ValueError("Zero total weight")
    scaled = tuple(w / peak for w in weights)
    total = fsum(scaled)
    return tuple(w / total for w in scaled)


def validate(p: Sequence[float]) -> None:
    if (
        not p
        or any(not isfinite(x) or not 0 <= x <= 1 for x in p)
        or not isclose(fsum(p), 1, rel_tol=0, abs_tol=1e-12)
    ):
        raise ValueError("Expected a probability distribution summing to one")


def entropy(p: Sequence[float]) -> float:
    validate(p)
    return fsum(-x * log2(x) for x in p if x)


def normalized_entropy(p: Sequence[float]) -> float:
    bits = entropy(p)
    return bits / log2(len(p)) if len(p) > 1 else 0.0


def disagreement(action_mass: Sequence[float]) -> float:
    validate(action_mass)
    # Sum distinct pairs to retain tiny minority probabilities.
    return 2 * fsum(x * y for i, x in enumerate(action_mass) for y in action_mass[:i])


@dataclass(frozen=True)
class Hypothesis:
    intent: str
    action: str
    probability: float


def aggregate(hypotheses: Sequence[Hypothesis]) -> dict[str, float]:
    validate([h.probability for h in hypotheses])
    seen = set()
    groups: dict[str, list[float]] = {}
    for h in hypotheses:
        if not h.intent.strip() or not h.action.strip() or h.intent in seen:
            raise ValueError("Expected unique intent IDs and nonempty labels")
        seen.add(h.intent)
        groups.setdefault(h.action, []).append(h.probability)
    return {key: fsum(values) for key, values in groups.items()}


def expected_loss(p: Sequence[float], losses: Sequence[float]) -> float:
    validate(p)
    if len(p) != len(losses) or any(not isfinite(v) or v < 0 for v in losses):
        raise ValueError("Expected one finite nonnegative loss per hypothesis")
    return fsum(x * v for x, v in zip(p, losses, strict=True))


def minimum_risk(p: Sequence[float], losses: Matrix) -> tuple[int, float]:
    """Return first optimal action index and Bayes risk."""
    if not losses:
        raise ValueError("At least one action required")
    risks = [expected_loss(p, row) for row in losses]
    best = min(range(len(risks)), key=risks.__getitem__)
    return best, risks[best]


def evpi(p: Sequence[float], losses: Matrix) -> float:
    _, risk = minimum_risk(p, losses)
    oracle = [min(column) for column in zip(*losses, strict=True)]
    return max(0.0, risk - expected_loss(p, oracle))


@dataclass(frozen=True)
class Observation:
    probability: float
    posterior: Vector
    action: int
    risk: float


@dataclass(frozen=True)
class Information:
    evsi: float
    gain_bits: float
    replies: tuple[Observation | None, ...]

    def net_value(self, cost: float) -> float:
        if not isfinite(cost) or cost < 0:
            raise ValueError("Invalid acquisition cost")
        return self.evsi - cost


def information(p: Sequence[float], losses: Matrix, channel: Matrix) -> Information:
    """Evaluate P(reply | intent), one row per intent. Impossible replies map to None."""
    _, risk = minimum_risk(p, losses)
    if len(channel) != len(p):
        raise ValueError("Expected one reply distribution per intent")
    for row in channel:
        validate(row)
    replies: list[Observation | None] = []
    for likelihood in zip(*channel, strict=True):
        joint = tuple(x * y for x, y in zip(p, likelihood, strict=True))
        mass = fsum(joint)
        if mass == 0:
            replies.append(None)
            continue
        posterior = normalize(joint)
        action, residual = minimum_risk(posterior, losses)
        replies.append(Observation(mass, posterior, action, residual))
    remaining = fsum(r.probability * r.risk for r in replies if r)
    uncertainty = fsum(r.probability * entropy(r.posterior) for r in replies if r)
    return Information(
        max(0.0, risk - remaining), max(0.0, entropy(p) - uncertainty), tuple(replies)
    )
