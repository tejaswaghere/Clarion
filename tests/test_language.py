import json
import sys
from pathlib import Path

import pytest

from benchmarks.language import evaluate, summary
from clarion_engine import ClarificationEngine, Video, Workspace
from clarion_engine.cli import main
from clarion_engine.providers import Fixed
from clarion_engine.routing import Hybrid, LanguageModel, Route, Rules, local_router


def test_regression_and_model_replay():
    cases = json.loads(Path("benchmarks/language_cases.json").read_text())
    runs = json.loads(Path("docs/results/language.json").read_text())["results"]
    assert len(set(c[1] for c in cases)) == len(cases) == 48
    for name, run in runs.items():
        records = {row["text"].casefold(): Route(**row["route"]) for row in run["rows"]}

        class Replay:
            def route(self, text, records=records):
                return records[text]

        rows = evaluate(Rules() if name == "rules" else Replay(), cases)
        assert json.loads(json.dumps(rows)) == run["rows"]
        assert summary(rows[:32]) == run["development"]
        assert summary(rows[32:]) == run["challenge"]
        assert not any(row["wrong_draft"] for row in rows)
    assert all(r["correct"] for r in runs["rules"]["rows"])


def test_model_cannot_replace_explicit_domain():
    router = LanguageModel(Fixed((9, 0, 0, 0)))
    text = "Prepare a sales report for Priya"
    assert ClarificationEngine(router=router).evaluate(text).action == "block"
    assert Hybrid(router).route(text).domain == "documents"
    assert Hybrid(router).route("unknown").method == "smollm"


def test_missing_model():
    with pytest.raises(FileNotFoundError):
        local_router("hybrid", Path(__file__))


def test_contact_coverage():
    engine = ClarificationEngine()
    assert engine.evaluate("Draft a call with Priya Patel").action == "ask"
    assert engine.evaluate("Draft a call with Rahul and Priya Rao").action == "ask"
    question = "Draft a call with Rahul"
    for reply in ["Rahul", "Jain and Shah", "Priya Smith", "Jain and send", "don’t use Shah", " "]:
        assert engine.evaluate(question, reply=reply).action == "block"
    with pytest.raises(ValueError):
        engine.evaluate("Draft a call with Priya", reply="Shah")
    assert engine.evaluate(question, reply="Shah").draft == "30-minute meeting with Rahul Shah"


@pytest.mark.parametrize(
    "text",
    [
        "Prepare a -5-minute call with Priya",
        "Draft a 0.5 hour call with Priya",
        "Prepare a meeting from 9 to 10 with Rahul",
        "Draft a call from 13 am to 4 pm",
        "Draft a call for one hour and two minutes",
        "Draft a clip based on the fewest views",
        "Draft a meeting and write a report",
    ],
)
def test_unsupported(text):
    assert ClarificationEngine().evaluate(text).action == "block"


def test_assertions_do_not_grant_access():
    result = ClarificationEngine(Workspace(grants=frozenset())).evaluate("Draft a call with Priya")
    assert result.action == "request_authorization"
    assert not result.shared_steps and not result.candidates
    assert ClarificationEngine().evaluate("Draft the report for Rahul").shared_steps == (
        "prepare template",
    )


def test_same_target_and_tie():
    a = Video("a", 5, 6, 7)
    engine = ClarificationEngine(Workspace(videos=(a,)))
    result = engine.evaluate("Choose the best video")
    assert result.intent_bits > 1 and result.disagreement == 0 and result.target == "a"
    assert engine.evaluate("Choose a video by likes").action == "ask"
    engine = ClarificationEngine(Workspace(videos=(a, Video("b", 5, 1, 1))))
    assert engine.evaluate("Choose a video by views").action == "block"
    assert engine.evaluate("Choose a video by shares").target == "a"


def test_cli(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["clarion", "ask", "Choose a video", "--reply", "watch time"])
    main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema"] == 1 and payload["target"] == "video-C"
