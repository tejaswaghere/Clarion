"""Synthetic sales records. Resolve the audience separately from permission to read."""

import json
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path

from clarion_engine.planning import Plan, Step, reusable

AUDIENCES = ("regional", "finance")
RECORDS = {"shared": (35, 65), "regional": (15, 20), "finance": (50, 75, 25)}
GRANTS = frozenset({"draft", "shared", "regional", "finance"})
MODES = ("early", "progressive", "restart")


def report_plan(audience: str, scope: str, revision: int) -> Plan:
    if audience not in AUDIENCES or scope not in {"common", "restricted"} or revision not in (1, 2):
        raise ValueError("Unknown audience, scope or snapshot")
    source = "shared" if scope == "common" else audience
    return Plan(
        (
            Step("read", (source, str(revision)), permission=source),
            Step("sum", requires=("read",), permission=source),
            Step("template", ("sales",), permission="draft"),
            Step("render", (audience,), ("sum", "template"), "draft"),
        )
    )


@dataclass
class Desk:
    cache: dict[str, tuple[Step, object]] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)

    def prepare(
        self,
        audiences: tuple[str, ...],
        scope: str,
        revision: int,
        grants: frozenset[str],
        restart: bool = False,
    ) -> None:
        """Revalidate cached work and compute only authorized common operations."""
        plans = tuple(report_plan(a, scope, revision) for a in audiences)
        shared = reusable(plans, grants)
        kept = ()
        if self.cache and not restart and "draft" in grants:
            previous = Plan(tuple(step for step, _ in self.cache.values()))
            kept = reusable((previous, *plans), grants)
        discarded = [name for name, (step, _) in self.cache.items() if step not in kept]
        for name in discarded:
            del self.cache[name]
            self.events.append(dict(event="invalidate", step=name))
        if "draft" not in grants:
            return
        for step in shared:
            if step.name in self.cache:
                continue
            if step.name == "read":
                source, version = step.inputs
                # Independent execution guard. A known audience is not a grant.
                if source not in grants or any(
                    source != ("shared" if scope == "common" else a) for a in audiences
                ):
                    raise PermissionError("Audience access mismatch")
                value = RECORDS[source] + ((10,) if version == "2" else ())
            elif step.name == "sum":
                value = sum(self.cache["read"][1])
            elif step.name == "template":
                value = "Sales"
            elif step.name == "render":
                if len(audiences) != 1 or step.inputs != audiences:
                    raise PermissionError("Unresolved audience")
                value = (self.cache["template"][1], audiences[0], self.cache["sum"][1])
            else:
                raise ValueError("Unknown operation")
            self.cache[step.name] = (step, value)
            self.events.append(dict(event=step.name, inputs=step.inputs))


def simulate(scope: str, first: str, change: str, mode: str) -> dict:
    if mode not in MODES or change not in ("none", "correct", "refresh", "revoke", "blank"):
        raise ValueError("Invalid simulation")
    desk = Desk()
    if mode != "early":
        desk.prepare(AUDIENCES, scope, 1, GRANTS)
    before = len(desk.events)
    desk.events.append(dict(event="ask", reply=None if change == "blank" else first))
    final = first
    if change != "blank":
        desk.prepare((first,), scope, 1, GRANTS)
        if change != "none":
            if change == "correct":
                final = next(a for a in AUDIENCES if a != first)
            grants = GRANTS if change != "revoke" else GRANTS - {"shared", first}
            desk.events.append(dict(event=change))
            desk.prepare(
                (final,), scope, 2 if change == "refresh" else 1, grants, mode == "restart"
            )
    draft = desk.cache.get("render", (None, None))[1]
    expected = None
    if change not in ("blank", "revoke"):
        total = 100 if scope == "common" else {"finance": 150, "regional": 35}[final]
        expected = ("Sales", final, total + 10 * int(change == "refresh"))
    names = [e["event"] for e in desk.events]
    work = sum(n in ("read", "sum", "template", "render") for n in names)
    return dict(
        scope=scope,
        first=first,
        change=change,
        mode=mode,
        correct=draft == expected,
        draft=draft,
        before=before,
        reads=names.count("read"),
        work=work,
        events=desk.events,
    )


def experiment() -> dict:
    rows = [
        simulate(*args)
        for args in product(
            ("common", "restricted"),
            AUDIENCES,
            ("none", "correct", "refresh", "revoke", "blank"),
            MODES,
        )
    ]
    summary = {
        m: {
            key: sum(r[key] for r in rows if r["mode"] == m)
            for key in ("correct", "before", "reads", "work")
        }
        for m in MODES
    }
    return dict(schema=1, summary=summary, rows=rows)


if __name__ == "__main__":
    result = experiment()
    print(result["summary"])
    Path("docs/results/reporting.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
    )
