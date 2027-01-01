"""Build an offline, read-only interactive report from saved runs."""

import json
from pathlib import Path

from .scenarios import suite


def build(root: Path = Path("docs/results")) -> str:
    data = {"requests": [c.request.instruction for c in suite()], "runs": {}}
    for name in ("workflows", "model"):
        source = json.loads((root / f"{name}.json").read_text(encoding="utf8"))
        for policy, run in source["results"].items():
            if [r["case"] for r in run["episodes"]] != [c.name for c in suite()]:
                raise ValueError("Scenario order mismatch")
            data["runs"][policy] = run
    overlap = json.loads((root / "overlap.json").read_text(encoding="utf8"))
    data["overlap"] = [
        dict(
            context=row["context"],
            joint=row["runs"]["joint"],
            waiting=row["runs"]["timing_only"]["cost"],
        )
        for row in overlap["rows"]
    ]
    data["feedback"] = json.loads((root / "feedback.json").read_text(encoding="utf8"))["rows"]
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    return template.replace(
        "__DATA__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    )


if __name__ == "__main__":
    Path("docs/results/explorer.html").write_text(build(), encoding="utf8", newline="\n")
