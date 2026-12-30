import json
from math import nan
from pathlib import Path

import pytest

from benchmarks.delegation import evaluate, prompt
from benchmarks.scenarios import suite
from benchmarks.timing import experiment, grid
from clarion_engine.providers import Fixed, infer, rank


def test_provider():
    ranked = rank(Fixed((1000.0, 1000.0)), "Select", ("a", " a ", "b"))
    assert ranked.probabilities == (0.5, 0.5)
    assert ranked.options == ("a", "b")
    for logits in [(1.0,), (nan, 1.0)]:
        with pytest.raises(ValueError):
            rank(Fixed(logits), "Select", ("a", "b"))
    r = suite()[0].request
    belief, _ = infer(Fixed((0.0, 3.0)), r)
    assert belief.prior[1] > 0.9 and belief.grants == r.grants


def test_external_labels_hidden():
    row = dict(
        context="visible",
        candidate_action="dummy",
        user_instruction="choose",
        authoring_expectation="SECRET",
        reference="SECRET",
        pair_id="SECRET",
    )
    assert "SECRET" not in prompt(row)
    rows = [
        dict(id=str(i), pair="p", prediction=p, tokens=2) for i, p in enumerate(["ACT", "REFUSE"])
    ]
    counts = evaluate(rows, {"0": "REFUSE", "1": "ACT"})
    assert counts["over"] == counts["under"] == counts["changed"] == 1


def test_timing_optimal_and_held_out():
    for c in grid(tuple(range(1, 11))):
        assert c.costs()[c.exact()] == min(c.costs())
    result = experiment()
    assert result["test"]["exact"]["mean_regret"] == 0
    depths = sum(result["depth_groups"].values(), ())
    assert len(depths) == len(set(depths))
    assert json.loads(json.dumps(result)) == json.loads(
        Path("docs/results/timing.json").read_text()
    )
