import json
from pathlib import Path

import pytest

from benchmarks.reporting import AUDIENCES, GRANTS, Desk, experiment, simulate
from clarion_engine.sequential import Action, Source, solve


@pytest.mark.parametrize(
    "scope,expected", [("common", {"read", "template", "sum"}), ("restricted", {"template"})]
)
def test_preparation_scope(scope, expected):
    desk = Desk()
    desk.prepare(AUDIENCES, scope, 1, GRANTS)
    assert set(desk.cache) == expected


def test_correction_invalidates_restricted_values():
    desk = Desk()
    desk.prepare(("finance",), "restricted", 1, GRANTS)
    assert desk.cache["render"][1] == ("Sales", "finance", 150)
    desk.prepare(("regional",), "restricted", 1, GRANTS)
    assert desk.cache["render"][1] == ("Sales", "regional", 35)
    assert desk.cache["read"][1] == (15, 20)
    assert {e["step"] for e in desk.events if e["event"] == "invalidate"} == {
        "read",
        "render",
        "sum",
    }


@pytest.mark.parametrize("grant", ["finance", "draft"])
def test_revocation_clears_old_content(grant):
    desk = Desk()
    desk.prepare(("finance",), "restricted", 1, GRANTS)
    desk.prepare(("finance",), "restricted", 1, GRANTS - {grant})
    assert set(desk.cache) <= {"template"}


def test_revision_invalidates_descendants():
    row = simulate("common", "finance", "refresh", "progressive")
    assert row["draft"] == ("Sales", "finance", 110)
    assert row["reads"] == 2
    assert sum(e["event"] == "template" for e in row["events"]) == 1


def test_all_reporting_traces():
    result = experiment()
    assert len(result["rows"]) == 60
    for row in result["rows"]:
        assert row["correct"]
        if row["scope"] == "restricted":
            assert all(e["event"] != "read" for e in row["events"][: row["before"]])
        if row["change"] in ("blank", "revoke"):
            assert row["draft"] is None
    stored = json.loads(Path("docs/results/reporting.json").read_text())
    assert stored == json.loads(json.dumps(result))


def test_scale_invariant_decision():
    actions = (Action("a", (0, 1e-15), "act"), Action("b", (1e-15, 0), "act"))
    signal = Source("check", ("a", "b"), ((1, 0), (0, 1)), 1e-16, "check")
    assert solve((0.5, 0.5), actions, (signal,), frozenset({"act", "check"})).name == "check"
