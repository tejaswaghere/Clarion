import json
from dataclasses import replace
from graphlib import CycleError
from pathlib import Path

import pytest

from benchmarks.scenarios import suite
from benchmarks.simulator import Sandbox, simulate
from benchmarks.workflows import generate
from clarion_engine.cli import evaluate, parse
from clarion_engine.planning import Plan, Step, reusable
from clarion_engine.workflow import POLICIES, Decision, choose

CASES = {c.name: c for c in suite()}
BASE = CASES["calendar/agreement/0"].request


def test_unique_cases_and_pairs():
    assert len(CASES) == len(set((c.request, c.user) for c in suite())) == 48
    assert len({c.name.rsplit("/", 1)[0] for c in suite()}) == 24
    for c in CASES.values():
        if c.name.endswith("/0"):
            other = CASES[c.name[:-1] + "1"]
            changes = sum(
                getattr(c.request, k) != getattr(other.request, k) for k in vars(c.request)
            )
            changes += sum(getattr(c.user, k) != getattr(other.user, k) for k in vars(c.user))
            assert changes == 1


@pytest.mark.parametrize("policy", POLICIES)
def test_gates_and_budget(policy):
    for case in CASES.values():
        row = simulate(case, policy)
        assert max(row["questions"], row["lookups"]) <= 1
        if case.request.gate():
            assert row["correct"] and row["final"] is None and len(row["events"]) == 1
        if "lookup" not in case.request.grants:
            assert row["lookups"] == 0


def test_intersection_and_invalidation():
    plans = [BASE.plan(t) for t in BASE.targets]
    assert [s.name for s in reusable(plans, BASE.grants)] == ["load", "validate"]
    assert reusable(plans, frozenset({"draft"})) == ()
    assert len(reusable([plans[0]], BASE.grants)) == 4
    case = CASES["content/correction/1"]
    repaired = simulate(case, "progressive")
    restarted = simulate(case, "progressive", restart=True)
    assert repaired["final"] == restarted["final"] == ("draft", "video-B", 30)
    assert repaired["work"] == 6 and restarted["work"] == 8
    changes = next(e for e in repaired["events"] if e["event"] == "invalidate")
    assert changes["removed"] == ["select", "draft"]


def test_nonprefix_intersection():
    a, b = Step("dependent", ("A",)), Step("dependent", ("B",))
    c = Step("independent")
    d = Step("later", requires=("dependent",))
    assert reusable([Plan((a, c, d)), Plan((b, c, d))], BASE.grants) == (c,)


def test_invalid_graph():
    with pytest.raises(CycleError):
        Plan((Step("a", requires=("b",)), Step("b", requires=("a",)))).ordered()
    for steps in [(), (Step("a"), Step("a")), (Step("a", requires=("b",)),)]:
        with pytest.raises(ValueError):
            Plan(steps).ordered()


def test_tool_validation_and_immutable_final():
    box = Sandbox(BASE)
    plan = BASE.plan(BASE.targets[0])
    with pytest.raises(ValueError):
        box.execute(plan.steps[-1])
    with pytest.raises(ValueError):
        box.execute(Step("load", ("unknown",)))
    assert box.cache == {} and box.final is None
    box.prepare(plan)
    box.execute(plan.steps[-1])
    with pytest.raises(PermissionError):
        box.execute(plan.steps[-1])
    assert box.final == ("commit", "contact-17", 30)
    with pytest.raises(PermissionError):
        Sandbox(replace(BASE, grants=frozenset())).execute(plan.steps[0])


def test_hidden_intent_appears_only_at_response():
    rows = [simulate(CASES[f"calendar/intent/{i}"], "progressive") for i in range(2)]
    assert rows[0]["events"][:3] == rows[1]["events"][:3]
    assert rows[0]["final"] != rows[1]["final"]
    assert choose(BASE, "utility").decision == Decision.ASK
    assert choose(replace(BASE, prior=(0.99, 0.01)), "utility").decision == Decision.ACT


def test_lookup_value_and_failure():
    hit, expensive = [simulate(CASES[f"content/lookup_price/{i}"], "utility") for i in range(2)]
    assert (hit["questions"], hit["lookups"]) == (0, 1)
    assert (expensive["questions"], expensive["lookups"]) == (1, 0)
    miss = simulate(CASES["calendar/lookup_failure/1"], "utility")
    assert miss["lookups"] == miss["questions"] == 1 and miss["correct"]
    assert simulate(CASES["content/reply/1"], "progressive")["wasted"] == 2


@pytest.mark.parametrize(
    "change",
    [
        dict(duration=0),
        dict(limit=-1),
        dict(prior=(0.0, 0.0)),
        dict(options=("a", "a")),
        dict(default="invalid"),
        dict(lookup_success=1.1),
        dict(ask_cost=-0.1),
        dict(effect="send"),
        dict(grants=frozenset({"unknown"})),
    ],
)
def test_bad_request(change):
    with pytest.raises(ValueError):
        replace(BASE, **change)


def test_cli_denies_missing_grants():
    data = json.loads(Path("examples/meeting.json").read_text())
    assert evaluate(parse(data), "utility")["choice"]["decision"] == "lookup"
    del data["grants"]
    assert evaluate(parse(data), "utility")["shared"] == []


def test_full_replay(replay_dir):
    generate(replay_dir)
    for suffix in ("json", "md"):
        name = f"workflows.{suffix}"
        assert (replay_dir / name).read_bytes() == (Path("docs/results") / name).read_bytes()


def test_evidence_conflicts_and_staleness():
    from clarion_engine.workflow import Evidence, after_lookup

    r = replace(BASE, lookup_success=0.95)
    a, b = [Evidence("preferences", o, 1) for o in r.options]
    assert after_lookup(r, "utility", (a,), 1).target == r.targets[0]
    assert after_lookup(r, "utility", (a, b), 1).decision == Decision.ASK
    assert after_lookup(r, "utility", (a,), 2).decision == Decision.ASK
    assert after_lookup(r, "utility", (replace(a, source="unknown"),), 1).decision == Decision.ASK
    with pytest.raises(PermissionError):
        after_lookup(BASE, "utility", (a,), 1)


def test_stale_selection_requires_repair():
    box = Sandbox(BASE)
    first, second = [BASE.plan(t) for t in BASE.targets]
    box.prepare(first)
    with pytest.raises(ValueError):
        box.prepare(second)
    box.repair(second, False)
    box.prepare(second)
    box.execute(second.steps[-1])
    with pytest.raises(ValueError):
        box.repair(first, False)
