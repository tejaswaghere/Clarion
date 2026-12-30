import json
from dataclasses import replace
from math import fsum
from pathlib import Path

import pytest

from benchmarks.history import History, estimate, evaluate, experiment, probabilities
from clarion_engine.timing import Timing


@pytest.mark.parametrize("n,k", [(0, 0), (1, -1), (2, 3), (1, True)])
def test_invalid_counts(n, k):
    with pytest.raises(ValueError):
        History(n, k)


def test_small_sample():
    assert probabilities(2, 0.5) == (0.25, 0.5, 0.25)
    assert fsum(probabilities(64, 0.75)) == pytest.approx(1.0)
    assert estimate(History(1, 0), "smoothed") == pytest.approx(1 / 3)
    assert estimate(History(1, 1), "empirical") == 1.0


def test_separate_historical_and_actual_rates():
    t = Timing(1, 6, 4, 0.0, 0.75, 1, 1.0, True)

    def raw(rate):
        return next(row for row in evaluate(t, (1,), rate) if row["method"] == "empirical")

    assert raw(0.0)["replacements"] == 0.75
    assert raw(1.0)["replacements"] == 0.0
    assert raw(0.25)["cost"] == pytest.approx(0.75 * raw(0.0)["cost"] + 0.25 * raw(1.0)["cost"])
    assert all(
        row["replacements"] == 0 for row in evaluate(replace(t, allow_provisional=False), (4,))
    )


def test_history_replay():
    result = experiment()
    assert result == json.loads(Path("docs/results/history.json").read_text())
    assert all(row["mean"]["regret"] >= 0 for row in result["summaries"] + result["drift"])
    assert all(
        row["mean"]["cost"] > 9.34375
        for row in result["drift"]
        if row["current"] == 0.75 and row["method"] != "timing_only"
    )
