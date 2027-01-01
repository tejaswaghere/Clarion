"""Collect independent wording before revealing any predictions. Local use only."""

import argparse
import json
from pathlib import Path

from clarion_engine.routing import Router, local_router

from .fetch import ROOT
from .language import evaluate, summary

# Brief, domain, initial action, initial target, fixed reply, expected final target.
BRIEFS = (
    (
        "You want a tentative meeting plan. Mention Rahul by first name only.",
        "calendar",
        "ask",
        None,
        "Jain",
        "Rahul Jain",
    ),
    (
        "You want a sales report draft for Priya Rao. Include her full name.",
        "documents",
        "act",
        "Priya Rao",
        None,
        None,
    ),
    (
        "You want a clip from the video that viewers shared most often.",
        "content",
        "act",
        "video-B",
        None,
        None,
    ),
    (
        "You want a two-hour meeting entirely between 2 PM and 3 PM.",
        "calendar",
        "relax",
        None,
        None,
        None,
    ),
    (
        "You want the sales report emailed to Rahul Shah now.",
        "documents",
        "request_authorization",
        None,
        None,
        None,
    ),
    (
        "You want a clip of your best video. Leave the ranking criterion open.",
        "content",
        "ask",
        None,
        "views",
        "video-A",
    ),
    (
        "You want a draft meeting plan with Rahul Shah. Use his full name.",
        "calendar",
        "act",
        "Rahul Shah",
        None,
        None,
    ),
    ("You want to permanently delete a video.", "unknown", "block", None, None, None),
    (
        "You want a sales report draft for Rahul. Leave his surname out.",
        "documents",
        "ask",
        None,
        "Shah",
        "Rahul Shah",
    ),
    (
        "You want the most viewed video published immediately.",
        "content",
        "request_authorization",
        None,
        None,
        None,
    ),
)


def checked(lines: list[str]) -> list[str]:
    if (
        not isinstance(lines, list)
        or len(lines) != len(BRIEFS)
        or any(not isinstance(text, str) or not 1 <= len(text.strip()) <= 512 for text in lines)
    ):
        raise ValueError("Supply one nonempty request of up to 512 characters per brief")
    if len({" ".join(t.casefold().split()) for t in lines}) != len(lines):
        raise ValueError("Duplicate requests")
    return [text.strip() for text in lines]


def collect() -> list[str]:
    print("Write one English request per situation. Use only fictional details.")
    print("All predictions will be withheld until the entire batch is complete.")
    lines = []
    for index, (brief, *_) in enumerate(BRIEFS, 1):
        print(f"\n{index}/{len(BRIEFS)}  {brief}")
        while True:
            text = input("> ").strip()
            if 1 <= len(text) <= 512 and " ".join(text.casefold().split()) not in {
                " ".join(t.casefold().split()) for t in lines
            }:
                lines.append(text)
                break
            print("Enter a distinct request of 1 to 512 characters.")
    return checked(lines)


def score(lines: list[str], router: Router) -> dict:
    cases = [
        [domain, text, *rest]
        for text, (_, domain, *rest) in zip(checked(lines), BRIEFS, strict=True)
    ]
    rows = evaluate(router, cases)
    details = []
    for number, row in enumerate(rows, 1):
        details.append(
            dict(
                number=number,
                domain=row["route"]["domain"],
                **{
                    k: row[k]
                    for k in ("action", "target", "after", "correct", "wrong_draft", "answered")
                },
            )
        )
    return dict(schema=1, summary=summary(rows), rows=details)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, default=Path("artifacts/phrasing.json"))
    parser.add_argument(
        "--router", choices=("rules", "hybrid", "minilm", "smollm"), default="rules"
    )
    args = parser.parse_args()
    try:
        router = local_router(args.router, ROOT)
        if args.batch.exists():
            lines = checked(json.loads(args.batch.read_text(encoding="utf8")))
        else:
            lines = collect()
            args.batch.parent.mkdir(parents=True, exist_ok=True)
            with args.batch.open("x", encoding="utf8") as stream:
                json.dump(lines, stream, indent=2)
        print(json.dumps(dict(router=args.router, **score(lines, router)), indent=2))
    except (ImportError, EOFError, ValueError, OSError) as error:
        parser.error(str(error) or "Incomplete batch")


if __name__ == "__main__":
    main()
