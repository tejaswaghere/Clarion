import json
from dataclasses import replace
from pathlib import Path

import pytest

from benchmarks.documents import World, experiment, plan, score, worlds
from clarion_engine.cli import contingent
from clarion_engine.sequential import Action, Source, solve

ACT = (Action("left", (0, 1), "draft"), Action("right", (1, 0), "draft"))
ASK = Source("ask", ("l", "r"), ((1, 0), (0, 1)), 0.2, "ask")
P = (0.5, 0.5)
ALL = frozenset({"draft", "ask", "lookup"})


def test_permission_and_ties():
    assert solve(P, ACT, (ASK,), ALL).risk == 0.2
    assert solve(P, ACT, (ASK,), ALL, 0).name == "left"
    assert solve(P, ACT, (replace(ASK, cost=0.5),), ALL).name == "left"
    assert solve(P, ACT, (ASK,), ALL - {"ask"}).risk == 0.5
    with pytest.raises(PermissionError):
        solve(P, ACT, (ASK,), ALL - {"draft"})
    with pytest.raises(ValueError):
        solve(P, ACT, (ASK,), ALL).observe("grant")


def test_two_individually_useless_questions():
    # Independently reveal two attributes. Only their parity determines the draft.
    source1 = Source("a", ("0", "1"), ((1, 0), (1, 0), (0, 1), (0, 1)), 0.1, "lookup")
    source2 = Source("b", ("0", "1"), ((1, 0), (0, 1), (1, 0), (0, 1)), 0.1, "ask")
    actions = (Action("even", (0, 1, 1, 0), "draft"), Action("odd", (1, 0, 0, 1), "draft"))
    args = ((0.25,) * 4, actions, (source1, source2), ALL)
    assert solve(*args, budget=1).risk == 0.5
    policy = solve(*args, budget=2)
    assert policy.risk == pytest.approx(0.2)
    assert policy.observe("0").observe("1").name == "odd"
    assert policy.observe("1").observe("1").name == "even"


@pytest.mark.parametrize(
    "source",
    [
        replace(ASK, cost=-1),
        replace(ASK, outcomes=("x", "x")),
        replace(ASK, channel=((1, 0),)),
        replace(ASK, channel=((0.4, 0.4), (1, 0))),
        replace(ASK, name="left"),
        replace(ASK, cost=float("nan")),
    ],
)
def test_bad_source(source):
    with pytest.raises(ValueError):
        solve(P, ACT, (source,), ALL)


def test_plan_cli():
    raw = json.loads(Path("examples/report.json").read_text())
    assert contingent(raw, []).risk == pytest.approx(0.344)
    assert contingent(raw, ["ask=blank", "lookup=miss"]).name == "hold"
    assert contingent(raw, ["ask=blank", "lookup=regional"]).name == "regional"
    with pytest.raises(ValueError):
        contingent(raw, ["lookup=miss"])
    with pytest.raises(ValueError):
        contingent(raw, ["ask=blank", "ask=blank"])


def test_exact_cost_against_independent_world():
    for w in worlds():
        tree = plan(w, "sequential")
        values = score(w, tree)
        assert values["cost"] == pytest.approx(tree.risk)
        assert sum(values[k] for k in ("correct", "wrong", "hold")) == pytest.approx(1)
        assert tree.risk <= plan(w, "one_step").risk + 1e-12
        assert tree.risk <= plan(w, "ask_only").risk + 1e-12


def test_closed_set_fails_safely_on_unknown_reply():
    w = World(0.3, 0.55, 0.0, 0.1, 4.0)
    result = score(w, plan(w, "closed_set"))
    assert result["unexpected"] == pytest.approx(0.3)
    assert result["hold"] == pytest.approx(0.3)
    assert result["wrong"] == 0


def test_reproduce_document_metrics():
    assert experiment() == json.loads(Path("docs/results/documents.json").read_text())


def test_overtrust_is_evaluated_under_real_channel():
    rows = experiment()["rows"]
    assert (
        sum(r["policies"]["overtrust"]["cost"] > r["policies"]["sequential"]["cost"] for r in rows)
        == 46
    )
    assert (
        sum(r["policies"]["one_step"]["cost"] > r["policies"]["sequential"]["cost"] for r in rows)
        == 14
    )
