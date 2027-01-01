import json
from dataclasses import replace
from itertools import product
from math import prod
from pathlib import Path

import pytest

from benchmarks.feedback import Monitor, experiment, trace, transition
from clarion_engine.timing import Timing, expected_cost

TASK = Timing(1, 6, 2, 0.25, 0.25, 4, 1, True)


def test_missing_feedback_stalls_monitor():
    state = Monitor(True)
    assert not state.choose(TASK).provisional
    assert state.choose(TASK) == state.choose(replace(TASK, correction=0.75))
    assert transition(TASK, state, 0)[2] == {state: 1}
    assert trace(TASK, True, 0)["final_wrong"] == 1
    assert trace(TASK, True, 1)["final_wrong"] < 0.05
    with pytest.raises(ValueError):
        transition(TASK, state, 1.1)
    with pytest.raises(ValueError):
        state.update(1)


def test_permission_and_counter():
    state = Monitor(False)
    assert not state.choose(replace(TASK, allow_provisional=False)).provisional
    assert state.update(None) == state.update(False) == state
    for _ in range(3):
        state = state.update(True)
    assert state.update(False).evidence == 2
    assert state.update(True) == Monitor(True)


def test_enumerate_labels_independently():
    # Enumerate five tasks with complete feedback using the cost formula.
    cost = wrong = 0.0
    for labels in product((True, False), repeat=5):
        probability = prod(0.25 if label else 0.75 for label in labels)
        high = True
        count = 0
        for label in labels:
            cost += probability * expected_cost(TASK, Monitor(high).choose(TASK)) / 5
            count = max(0, count + (1 if label != high else -1))
            if count == 4:
                high = not high
                count = 0
        wrong += probability * high
    result = trace(TASK, True, 1, 5)
    assert result["cost"] == pytest.approx(cost)
    assert result["final_wrong"] == pytest.approx(wrong)


def test_feedback_reproduction():
    results = experiment()
    assert results == json.loads(Path("docs/results/feedback.json").read_text())
    for row in results["rows"]:
        assert row["cost"] >= row["oracle"]
        assert 0 <= row["audits"] <= row["audit"]
        assert 0 <= row["final_wrong"] <= 1
