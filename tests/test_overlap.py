import json
from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from benchmarks.overlap import experiment, grid, measure, rollout
from clarion_engine.timing import Schedule, Timing, expected_cost, schedule

BASE = Timing(4, 6, 5, 0.25, 0.25, 1, 0, True)


def test_no_grant_even_when_risk_free():
    t = replace(BASE, correction=0.0, allow_provisional=False)
    assert not schedule(t).provisional
    with pytest.raises(PermissionError):
        expected_cost(t, Schedule("early", True))
    with pytest.raises(PermissionError):
        rollout(t, Schedule("early", True), False, False)


def test_zero_wait_and_resolution():
    t = replace(BASE, resolves=1.0)
    assert schedule(t) == Schedule("defer", False)
    assert expected_cost(t, schedule(t)) == 9.0
    assert measure(t, schedule(t))["questions"] == 0
    assert measure(replace(BASE, delay=0), Schedule("early", True))["provisional"] == 0


def test_correction_reuses_only_safe_work():
    result = rollout(BASE, Schedule("early", True), False, True)
    assert result["latency"] == 14
    assert result["wasted"] == 5
    assert [e["step"] for e in result["events"] if e["event"] == "invalidate"] == ["render"]
    assert [e["inputs"] for e in result["events"] if e["event"] == "render"] == [
        ("regional",),
        ("finance",),
    ]
    assert sum(e["event"] == "read" for e in result["events"]) == 1


def test_flip_at_correction_threshold():
    # Two units of overlap, five per rebuild. The tie should favor confirmation.
    assert schedule(replace(BASE, resolves=0.0, correction=0.39)).provisional
    assert not schedule(replace(BASE, resolves=0.0, correction=0.4)).provisional
    assert not schedule(replace(BASE, resolves=0.0, correction=0.39, waste_price=1.0)).provisional


@pytest.mark.parametrize(
    "changes",
    [
        {"delay": -1},
        {"draft": float("nan")},
        {"resolves": 1.01},
        {"correction": -1},
        {"interruption": float("inf")},
        {"allow_provisional": "yes"},
    ],
)
def test_invalid_timing(changes):
    with pytest.raises(ValueError):
        replace(BASE, **changes)


def assert_match(t):
    costs = []
    for ask, draft in product(("early", "defer"), (False, True)):
        if draft and not t.allow_provisional:
            continue
        plan = Schedule(ask, draft)
        cost = measure(t, plan)["cost"]
        costs.append(cost)
        assert expected_cost(t, plan) == pytest.approx(cost)
    assert expected_cost(t, schedule(t)) == pytest.approx(min(costs))


@given(
    st.integers(0, 20),
    st.integers(0, 20),
    st.integers(0, 20),
    st.floats(0.0, 1.0),
    st.floats(0.0, 1.0),
    st.floats(0.0, 10.0),
)
@settings(max_examples=50, deadline=None)
def test_formula_matches_event_simulation(s, d, b, p, r, k):
    assert_match(Timing(s, d, b, p, r, 1, k, True))


def test_all_settings_and_replay():
    for t in grid():
        assert_match(t)
    report = experiment()
    assert len(report["rows"]) == 576
    allowed = report["summary"]["permitted"]["means"]
    assert allowed["separate"]["worse_than_joint"] == 26
    assert allowed["separate"]["latency"] < allowed["joint"]["latency"]
    restricted = report["summary"]["restricted"]["means"]
    assert restricted["joint"] == restricted["timing_only"]
    assert report == json.loads(Path("docs/results/overlap.json").read_text())
