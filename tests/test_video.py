from dataclasses import fields
from pathlib import Path

import pytest

from benchmarks import video
from benchmarks.policies import State, decide
from benchmarks.video import Config, generate, run, visible


def test_original_counts():
    result = run(Config())
    assert result["scenarios"] == 81
    assert len(result["trace"]) == 27
    expected = {
        "views": (45, 0),
        "majority": (51, 0),
        "always": (81, 81),
        "two": (75, 54),
        "all": (81, 72),
    }
    for name, (correct, asks) in expected.items():
        s = result["summary"][name]
        assert s["incorrect_cases"] == 81 - correct
        assert s["question_cases"] == asks
        assert s["success"] == pytest.approx(correct / 81)
    assert result["trace"]["CAB"]["policies"]["majority"]["direct"] == "C"


def test_one_policy_input_per_triple_for_all_private_preferences(monkeypatch):
    observed = []

    def spy(state):
        observed.append(state)
        return decide(state)

    monkeypatch.setattr(video, "decide", spy)
    run(Config())
    assert len(observed) == len({s.winners for s in observed}) == 27
    assert {f.name for f in fields(State)} == {
        "winners",
        "hypotheses",
        "channel",
        "ask_cost",
        "wrong_cost",
    }
    assert all(s == visible(s.winners, Config()) for s in observed)


def test_false_agreement():
    row = run(Config(omit_watch=True))["trace"]["AAB"]
    assert row["risk"] == row["disagreement"] == 0
    assert row["policies"]["utility"]["error_by_intent"] == [0, 0, 1]
    assert row["policies"]["always"]["error_by_intent"] == [0, 0, 0]


def test_bits_and_utility_diverge():
    plans, stats = decide(visible("AAA", Config()))
    assert stats["gain_bits"] > 1 and stats["evsi"] == 0
    assert plans["gain"].ask and not plans["utility"].ask


@pytest.mark.parametrize(
    "config,asks",
    [
        (Config(ask=1 / 3), 18),
        (Config(ask=0.8), 0),
        (Config(ask=0.8, wrong=10), 72),
        (Config(incomplete=1), 0),
        (Config(incomplete=0.8), 18),
        (Config(wrong=0), 0),
    ],
)
def test_action_threshold(config, asks):
    assert run(config)["summary"]["utility"]["question_cases"] == asks


def test_weights_and_replies():
    assert run(Config(shared=0.75))["summary"]["all"]["questions_per_task"] == pytest.approx(2 / 9)
    assert run(Config(prior=(1, 0, 0)))["summary"]["views"]["success"] == 1
    assert run(Config(noise=0.3))["summary"]["utility"]["success"] == pytest.approx(0.8)
    assert run(Config(incomplete=1))["summary"]["always"]["incorrect_cases"] is None


def test_recorded_replay(replay_dir):
    root = Path(__file__).resolve().parents[1]
    generate(root / "benchmarks/settings.json", replay_dir)
    for file in ("video.md", "video.json"):
        assert (replay_dir / file).read_bytes() == (root / "docs/results" / file).read_bytes()
