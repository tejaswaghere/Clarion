"""Pure dependency planning. Only simulated, repeatable work can be reused."""

from collections.abc import Iterable
from dataclasses import dataclass
from graphlib import TopologicalSorter


@dataclass(frozen=True)
class Step:
    name: str
    inputs: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    permission: str = "read"
    repeatable: bool = True


@dataclass(frozen=True)
class Plan:
    steps: tuple[Step, ...]

    def ordered(self) -> tuple[Step, ...]:
        nodes = {s.name: s for s in self.steps}
        if (
            not nodes
            or len(nodes) != len(self.steps)
            or any(
                not s.name or not s.permission or set(s.requires) - nodes.keys() for s in self.steps
            )
        ):
            raise ValueError("Missing or duplicate plan node")
        order = TopologicalSorter({s.name: s.requires for s in self.steps}).static_order()
        return tuple(nodes[name] for name in order)


def reusable(plans: Iterable[Plan], permissions: frozenset[str]) -> tuple[Step, ...]:
    """Intersection closed over dependencies, including arguments and permission."""
    orders = [p.ordered() for p in plans]
    if not orders:
        raise ValueError("No plans")
    common = set.intersection(*(set(order) for order in orders))
    kept: dict[str, Step] = {}
    for step in orders[0]:
        if (
            step in common
            and step.repeatable
            and step.permission in permissions
            and set(step.requires) <= kept.keys()
        ):
            kept[step.name] = step
    return tuple(kept.values())
