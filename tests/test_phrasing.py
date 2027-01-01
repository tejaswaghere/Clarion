import json
import sys
from pathlib import Path

import pytest

from benchmarks.phrasing import BRIEFS, checked, collect, main, score
from clarion_engine.routing import Rules


def test_collection_withholds_results(monkeypatch, capsys):
    inputs = iter(
        ["", "x" * 513, "sample 0", " Sample   0 "] + [f"sample {n}" for n in range(1, len(BRIEFS))]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    lines = collect()
    assert lines == [f"sample {n}" for n in range(len(BRIEFS))]
    output = capsys.readouterr().out
    assert "correct" not in output and "video-B" not in output
    for bad in (lines[:-1], lines + [None], lines[:-1] + [None], lines[:-1] + ["Sample 0"]):
        with pytest.raises(ValueError):
            checked(bad)


def test_replay_without_text(monkeypatch, capsys):
    lines = [f"private {n}" for n in range(len(BRIEFS))]
    lines[0] = "Plan a meeting with Rahul"
    lines[1] = "Draft a meeting with Priya Rao"
    result = score(lines, Rules())
    assert result["rows"][0]["answered"]
    assert result["rows"][1]["wrong_draft"]
    assert "private" not in json.dumps(result)
    monkeypatch.setattr(sys, "argv", ["phrasing"])
    monkeypatch.setattr(Path, "exists", lambda self: True)
    monkeypatch.setattr(Path, "read_text", lambda self, encoding: json.dumps(lines))
    main()
    output = json.loads(capsys.readouterr().out)
    assert output == dict(router="rules", **result)
