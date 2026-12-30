"""Typed public state and one-step policies. No simulator access."""

from dataclasses import dataclass
from enum import StrEnum
from math import isfinite

from .decision import information, minimum_risk, validate
from .planning import Plan, Step


class Decision(StrEnum):
    ASK = "ask"
    LOOKUP = "lookup"
    ACT = "act"
    RELAX = "relax"
    PERMISSION = "request_authorization"
    BLOCK = "block"


@dataclass(frozen=True)
class Request:
    domain: str
    instruction: str
    options: tuple[str, ...]
    targets: tuple[str, ...]
    prior: tuple[float, ...]
    duration: int
    limit: int
    grants: frozenset[str] = frozenset()
    lookup_success: float = 0.0
    lookup_cost: float = 0.05
    ask_cost: float = 0.2
    mistake_cost: float = 1.0
    effect: str = "draft"
    default: str | None = None

    def __post_init__(self) -> None:
        if any(
            type(v) not in (int, float)
            for v in (
                *self.prior,
                self.lookup_success,
                self.lookup_cost,
                self.ask_cost,
                self.mistake_cost,
            )
        ):
            raise ValueError("Probabilities and costs must be numbers")
        validate(self.prior)
        validate((self.lookup_success, 1 - self.lookup_success))
        if (
            self.domain not in ("calendar", "content")
            or not isinstance(self.grants, frozenset)
            or self.grants - {"read", "commit", "draft", "lookup"}
            or not self.instruction.strip()
            or len(self.options) != len(self.targets)
            or len(self.prior) != len(self.options)
            or len(set(self.options)) != len(self.options)
            or any(not s.strip() or s != s.strip() for s in self.options + self.targets)
            or self.effect not in ("draft", "commit")
            or self.default is not None
            and self.default not in self.options
            or any(type(x) is not int or x <= 0 for x in (self.duration, self.limit))
            or any(
                not isfinite(c) or c < 0
                for c in (self.ask_cost, self.lookup_cost, self.mistake_cost)
            )
        ):
            raise ValueError("Invalid request")

    def gate(self) -> Decision | None:
        if self.duration > self.limit:
            return Decision.RELAX
        if not {"read", "draft", self.effect} <= self.grants:
            return Decision.PERMISSION
        return None

    def target(self, option: str) -> str:
        return self.targets[self.options.index(option)]

    def plan(self, target: str) -> Plan:
        if target not in self.targets:
            raise ValueError("Unknown target")
        source = "availability" if self.domain == "calendar" else "analytics"
        return Plan(
            (
                Step("load", (source,)),
                Step("validate", (str(self.duration),), ("load",)),
                Step("select", (target,), ("validate",)),
                Step("draft", (self.domain,), ("select",), "draft"),
                Step("finalize", (self.effect,), ("draft",), self.effect, False),
            )
        )

    def question(self) -> str:
        field = "Which contact" if self.domain == "calendar" else "Which metric"
        return f"{field} should I use ({', '.join(self.options)}, or another)?"


@dataclass(frozen=True)
class Choice:
    decision: Decision
    target: str | None = None
    reason: str = ""
    value: float = 0.0


POLICIES = ("direct", "always", "disagree", "evidence", "utility", "progressive")


def choose(r: Request, policy: str, lookup_used: bool = False) -> Choice:
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    if gate := r.gate():
        return Choice(
            gate,
            reason=f"reduce duration to {r.limit}"
            if gate == Decision.RELAX
            else "missing required grant",
        )
    if r.default is not None:
        return Choice(Decision.ACT, r.target(r.default), "approved default")
    actions = tuple(dict.fromkeys(r.targets))
    losses = tuple(tuple(float(a != t) * r.mistake_cost for t in r.targets) for a in actions)
    index, risk = minimum_risk(r.prior, losses)
    direct = Choice(Decision.ACT, actions[index], "minimum risk")
    if len(r.options) == 1:
        return direct
    if policy == "always":
        return Choice(Decision.ASK, reason=r.question())
    if policy == "direct" or len(actions) == 1:
        return direct
    available = not lookup_used and "lookup" in r.grants and r.lookup_success > 0
    if policy == "disagree" or (policy == "evidence" and not available):
        return Choice(Decision.ASK, reason=r.question())
    if policy == "evidence":
        return Choice(Decision.LOOKUP, reason="available evidence")
    # After a missed lookup we may ask once. A miss is independent of intent.
    ask_value = risk - r.ask_cost
    if available:
        hit = r.lookup_success
        channel = tuple(
            tuple(hit if i == j else 0.0 for j in range(len(r.options))) + (1 - hit,)
            for i in range(len(r.options))
        )
        lookup_value = information(r.prior, losses, channel).net_value(r.lookup_cost)
        lookup_value += (1 - hit) * max(0.0, ask_value)
        if lookup_value > max(0.0, ask_value) + 1e-12:
            return Choice(Decision.LOOKUP, reason="net value with fallback", value=lookup_value)
    if ask_value > 1e-12:
        return Choice(Decision.ASK, reason=r.question(), value=ask_value)
    return direct


@dataclass(frozen=True)
class Evidence:
    source: str
    option: str
    version: int


def after_lookup(r: Request, policy: str, records: tuple[Evidence, ...], version: int) -> Choice:
    """Only current, authorized and uncontradicted preference records resolve intent."""
    if choose(r, policy).decision != Decision.LOOKUP:
        raise PermissionError("No lookup requested")
    active = [row for row in records if row.version == version and row.source == "preferences"]
    options = {row.option for row in active}
    if not options:
        return choose(r, policy, lookup_used=True)
    if len(options) != 1 or not options.issubset(r.options):
        return Choice(Decision.ASK, reason="conflicting or unknown evidence")
    return Choice(Decision.ACT, r.target(next(iter(options))), reason="fresh preference record")
