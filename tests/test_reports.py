import json
from dataclasses import replace
from pathlib import Path

import pytest

from benchmarks.calibration import analyze
from benchmarks.report import build
from benchmarks.scenarios import suite
from benchmarks.simulator import simulate
from benchmarks.workflows import summarize
from clarion_engine.questions import Question, ranked

ROOT = Path("docs/results")


def test_rank_questions_with_high_entropy_nuisance():
    # The first bit determines the chosen action. The second is irrelevant.
    prior = (0.45, 0.45, 0.05, 0.05)
    loss = ((0, 0, 1, 1), (1, 1, 0, 0))
    first = ((1, 0), (1, 0), (0, 1), (0, 1))
    second = ((1, 0), (0, 1), (1, 0), (0, 1))
    questions = [
        Question("target", "Which target?", first, 0.02),
        Question("format", "Which format?", second, 0.02),
    ]
    assert ranked(prior, loss, questions, "gain")[0].question.key == "format"
    best = ranked(prior, loss, questions)[0]
    assert best.question.key == "target" and best.net == pytest.approx(0.08)
    assert ranked(prior, loss, questions, asked=frozenset({"target"}))[0].net < 0


def test_no_duplicate_questions():
    q = Question("target", "Which?", ((1,),), 0.2)
    with pytest.raises(ValueError):
        ranked((1,), ((0,),), [q, q])


def test_calibration_artifact():
    record = json.loads((ROOT / "calibration.json").read_text())
    scores = analyze(record["rows"])
    assert scores["temperature"] == record["summary"]["temperature"]
    for key in ("raw", "calibrated", "exploratory_mean"):
        assert scores[key] == pytest.approx(record["summary"][key])


def test_model_replay_without_model():
    record = json.loads((ROOT / "model.json").read_text())
    for name, run in record["results"].items():
        rows = [
            simulate(
                c,
                name.removeprefix("model_"),
                belief=replace(c.request, prior=tuple(record["priors"][c.name])),
            )
            for c in suite()
        ]
        assert summarize(rows) == run["totals"]
        assert json.loads(json.dumps(rows)) == run["episodes"]


def test_explorer_current():
    assert build() == (ROOT / "explorer.html").read_text(encoding="utf8")


def test_generation_parser():
    from clarion_engine.providers import parse_intents

    assert parse_intents('["a","a","b"]', ("a", "b")) == ("a", "b")
    for raw in ("[]", "null", '["unknown"]', '{"name":"a"}', "run()", "Unstructured"):
        with pytest.raises(ValueError):
            parse_intents(raw, ("a",))


def test_generation_results():
    from benchmarks.generation import run
    from clarion_engine.providers import Generation

    for name in ("generation", "constrained"):
        record = json.loads((ROOT / f"{name}.json").read_text())
        rows = iter(record["rows"])

        class Replay:
            def generate(self, prompt, allowed, rows=rows):
                row = next(rows)
                assert row["instruction"] in prompt
                if allowed:
                    assert row["text"] in allowed
                return Generation(
                    row["text"], row["prompt_tokens"], row["completion_tokens"], row["stopped"]
                )

        assert json.loads(json.dumps(run(Replay(), name == "constrained"))) == record
