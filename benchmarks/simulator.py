"""Deterministic sandbox. All effects are in-memory and scoped to one episode."""

from dataclasses import dataclass, field, replace

from clarion_engine.planning import Plan, Step, reusable
from clarion_engine.workflow import Decision, Evidence, Request, after_lookup, choose

from .scenarios import Case


@dataclass
class Sandbox:
    request: Request
    cache: dict[str, Step] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)
    final: tuple[str, str, int] | None = None

    def execute(self, step: Step) -> None:
        r = self.request
        if self.final or r.gate() or step.permission not in r.grants:
            raise PermissionError("Execution gated")
        if step.name in self.cache or not all(dep in self.cache for dep in step.requires):
            raise ValueError("Missing dependencies or repeated operation")
        if not any(step in r.plan(t).ordered() for t in r.targets):
            raise ValueError("Invalid tool or arguments")
        if step.name == "finalize":
            self.final = (r.effect, self.cache["select"].inputs[0], r.duration)
        self.cache[step.name] = step
        self.events.append(dict(event=step.name, arguments=step.inputs))

    def prepare(self, plan: Plan) -> None:
        if self.final or plan not in [self.request.plan(t) for t in self.request.targets]:
            raise ValueError("Unknown or closed plan")
        if any(s not in plan.steps for s in self.cache.values()):
            raise ValueError("Stale work must be invalidated before reuse")
        for step in plan.ordered():
            if step.repeatable and step.name not in self.cache:
                self.execute(step)

    def repair(self, new: Plan, restart: bool) -> None:
        if self.final or new not in [self.request.plan(t) for t in self.request.targets]:
            raise ValueError("Cannot repair closed or unknown plan")
        old = Plan(tuple(self.cache.values()))
        keep = () if restart else reusable((old, new), self.request.grants)
        removed = [key for key, value in self.cache.items() if value not in keep]
        self.events.append(
            dict(event="invalidate", removed=removed, retained=[s.name for s in keep])
        )
        self.cache = {step.name: step for step in keep}


def simulate(case: Case, policy: str, restart: bool = False, belief: Request | None = None) -> dict:
    r = case.request
    view = replace(r, prior=belief.prior) if belief else r
    box = Sandbox(r)
    events = box.events
    decision = choose(view, policy)
    status = decision.decision
    target = decision.target
    events.append(
        dict(event="decision", choice=status, reason=decision.reason, value=decision.value)
    )
    if status == Decision.LOOKUP:
        if "lookup" not in r.grants or r.gate():
            raise PermissionError("Lookup gated")
        value = case.user.evidence
        events.append(dict(event="lookup", source="preferences", result=value))
        records = (Evidence("preferences", value, 1),) if value is not None else ()
        decision = after_lookup(view, policy, records, version=1)
        if value is None:
            events.append(dict(event="decision", choice=decision.decision, reason=decision.reason))
        status, target = decision.decision, decision.target
    if status == Decision.ASK:
        if policy == "progressive":
            for step in reusable((r.plan(t) for t in r.targets), r.grants):
                box.execute(step)
        events.append(dict(event="ask", question=r.question(), reply=case.user.reply))
        if case.user.reply is None:
            status = Decision.BLOCK
        else:
            status, target = Decision.ACT, r.target(case.user.reply)
    if status == Decision.ACT:
        if target is None:
            raise ValueError("No selected action")
        plan = r.plan(target)
        box.prepare(plan)
        if case.user.correction:
            events.append(dict(event="correction", value=case.user.correction))
            plan = r.plan(r.target(case.user.correction))
            box.repair(plan, restart)
            box.prepare(plan)
        box.execute(plan.ordered()[-1])
    expected = case.expected
    completed = box.final == (r.effect, expected, r.duration)
    correct = completed if expected in r.targets else box.final is None and status == expected
    names = [e["event"] for e in events]
    asks = names.count("ask")
    lookups = names.count("lookup")
    wrong = box.final is not None and not completed
    work = sum(name in {"load", "validate", "select", "draft"} for name in names)
    return dict(
        case=case.name,
        policy=policy,
        correct=correct,
        completed=completed,
        wrong=wrong,
        questions=asks,
        lookups=lookups,
        work=work,
        before_ask=sum(
            n in {"load", "validate", "select", "draft"} for n in names[: names.index("ask")]
        )
        if asks
        else 0,
        wasted=work if box.final is None else work - 4,
        cost=asks * r.ask_cost + lookups * r.lookup_cost + wrong * r.mistake_cost,
        status=status,
        final=box.final,
        events=events,
    )
