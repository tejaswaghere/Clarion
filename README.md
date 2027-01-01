# Clarion

[![Checks](https://github.com/tejaswaghere/Clarion/actions/workflows/checks.yml/badge.svg)](https://github.com/tejaswaghere/Clarion/actions/workflows/checks.yml)

[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

**AI agents that know when to ask and when to act.**

Clarion is a Python research prototype for choosing when to ask a question, look up evidence, continue shared work or hold a decision. The core runs offline with the standard library. All tool effects are simulated.

> **Prepare last month's sales report for Rahul.**

If both possible recipients can see the same data, the agent can compute the total while the recipient is unresolved. If their access differs, even reading the records may be premature. Clarion compares the steps each interpretation requires, checks permissions and keeps only work whose dependencies remain valid.

[Quick start](#quick-start) · [Research notes](docs/research/related_work.md) · [Recorded results](docs/results/workflows-notes.md) · [Reproduction guide](docs/guides/reproduce.md)

## Quick start

Install Python 3.12 and uv, then run these commands from the directory where you want the clone.

```sh
git clone https://github.com/tejaswaghere/Clarion.git
cd Clarion
uv sync --locked --python 3.12
uv run --no-sync clarion ask "Prepare a sales report for Rahul"
uv run --no-sync clarion ask "Prepare a sales report for Rahul" --reply Jain
uv run --no-sync clarion analyze examples/meeting.json
uv run --no-sync python -m benchmarks.preview
```

Open [the local explorer](http://127.0.0.1:8765/) and switch between paired scenarios. Select a policy to see the steps it retained after a correction. Stop the preview with Ctrl+C. You can also open [explorer.html](docs/results/explorer.html) directly in a browser from your clone.

## Try a request

Use the local explorer form or call the Python API. Opening the HTML directly supports recorded examples only.

```python
from clarion_engine import ClarificationEngine

engine = ClarificationEngine()
request = "Prepare a clip from my best video"
print(engine.evaluate(request).question)
print(engine.evaluate(request, reply="shares").draft)  # 20-second clip from video-B
```

The local preview also accepts JSON at `POST /v1/ask` with a required `request` (up to 512 characters) and optional `reply` (up to 128). Repeat the original request when answering. A reply requires a pending question. The server stores no session. The default rules handle a small English vocabulary for meetings, sales reports and video selection. The `act` result describes a simulated draft. See [model comparisons and limitations](docs/results/language.md).

### Test your own wording

Run `uv run --no-sync python -m benchmarks.phrasing` in a terminal. Write ten short requests using the fictional situations shown. The program collects the full batch before revealing predictions. It saves the raw requests in the ignored local file `artifacts/phrasing.json`. Running it again replays the same batch. See [how to interpret the scores](docs/results/language.md#independent-wording).

## A decision with an incomplete answer

The [report example](examples/report.json) asks which team should receive a draft. If the user has no answer, the planner considers a directory lookup. The directory can be wrong.

```mermaid
flowchart LR
    A[Ask which team] -->|Regional| R[Regional draft]
    A -->|Finance| F[Finance draft]
    A -->|No answer| L[Look up preference]
    L -->|Regional| R
    L -->|Finance| H[Hold draft]
    L -->|No record| H
```

Why hold after a finance hit? The prior favors regional. With an 80% accurate directory, a finance hit raises the finance probability to only 57%. At four units per mistake, the expected loss of a finance draft exceeds the 0.6 cost of waiting. [Inspect the assumptions and full grid](docs/results/documents.md).

```sh
uv run --no-sync clarion plan examples/report.json
uv run --no-sync clarion plan examples/report.json --observe ask=blank --observe lookup=finance
```

The planner accepts an explicit model and grants. Observations update the belief and cannot grant permissions.

## What the experiments found

| Experiment | Observation |
|---|---|
| [Video selection](docs/results/analysis.md) | Comparing all three winners preserved 81/81 correct choices and saved nine questions. |
| [Calendar and content](docs/results/workflows-notes.md) | Evidence first handled 48/48 cases with 28 questions. The utility rule asked as often and made two mistakes. |
| [Missing recipients](docs/results/documents.md) | Assuming 99% directory accuracy increased wrong drafts from 6.79% to 12.81% across 108 settings. |
| [Report corrections](docs/results/reporting.md) | Selective repair used 92 operations versus 108 for restart. Asking early used 84. |
| [Timing and repair](docs/results/overlap.md) | Choosing when to ask and whether to draft jointly reduced cost in 26 of 288 permitted settings and tied in 262. |
| [Selective feedback](docs/results/feedback.md) | Audits helped detect a falling correction rate. At a steady high rate, extra feedback increased false switches. |
| [Learning from corrections](docs/results/history.md) | When the correction rate rose from 25% to 75%, waiting for confirmation beat both estimates at every tested history size. |
| [Local model](docs/results/model-notes.md) | Constrained decoding produced eight valid lists. Only one contained exactly the intended interpretations. |

These experiments use separate protocols. Synthetic prior probabilities, costs and observation channels are supplied by the experimenter. The results do not demonstrate reliable behavior on arbitrary natural-language tasks.

## Python example

```python
from clarion_engine.decision import information

answer = information(
    p=(0.5, 0.5),
    losses=((0, 1), (1, 0)),
    channel=((0.75, 0.25), (0.25, 0.75)),
)
print(round(answer.net_value(cost=0.30), 2))  # -0.05
```

The reply reduces expected loss by 0.25. Paying 0.30 would increase total cost.

## Reproduce and extend

- Run `uv run --no-sync python -m pytest -q` for the test suite. No model download is needed.
- See the [reproduction guide](docs/guides/reproduce.md) for Windows setup, benchmark commands, the local API and optional CPU inference.
- Read the [mathematics](docs/research/mathematics.md), [prior work](docs/research/related_work.md), [roadmap](ROADMAP.md) and [current status](STATUS.md).

Created by [Tejas Waghere](https://github.com/tejaswaghere). Clarion is a working name. The local package uses `clarion_engine` and has no published PyPI release.

## License

Copyright 2026 Tejas Waghere. Clarion's original code is licensed under the [Apache License, Version 2.0](LICENSE). External data, model weights and dependencies retain their own licenses. See [third-party materials](docs/decisions/0002-external.md) for the optional research inputs.
