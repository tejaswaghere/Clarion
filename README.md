# Clarion

[![Checks](https://github.com/tejaswaghere/Clarion/actions/workflows/checks.yml/badge.svg)](https://github.com/tejaswaghere/Clarion/actions/workflows/checks.yml)

**AI agents that know when to ask and when to act.**

Research prototype by [Tejas Waghere](https://github.com/tejaswaghere). Clone this repository and run from its root. The core uses only the Python standard library. The project is not published on PyPI.

*AI agents that know when to ask and when to act.*

Clarion is a working name for a local decision-theory experiment. Suppose “best video” could mean most views, shares or watch time. If the same video wins all three, identifying the user's metric provides information but cannot improve selection.

**Implemented** — a dependency-free Python library for finite decisions, seven experimental policies and a reproducible simulator. [The uniform run](docs/results/video.md) selected correctly in all 81 cases with 72 questions by comparing all winners. A cost-aware rule tied it. [See when the policies diverge](docs/results/analysis.md).

## Plan under unreliable evidence

[Document experiment](docs/results/documents.md) ? [Observation model](examples/report.json)

Should a blank reply trigger a directory lookup? The planner builds a tree of permitted choices, weighs the cost of each observation and updates its belief after each outcome. On a synthetic 108-setting grid, assuming 99% directory accuracy raised the wrong-draft rate from 6.79% to 12.81%. The example below uses the local environment described under Run in VS Code.

```powershell
.\.venv\Scripts\clarion.exe plan examples/report.json
.\.venv\Scripts\clarion.exe plan examples/report.json --observe ask=blank --observe lookup=finance
```

## Stateful decision explorer

Open the [offline report](docs/results/explorer.html) in a browser after cloning, or use the local preview below. Switch paired scenarios to see which evidence, permissions or corrections change the result. Select a policy to inspect its steps. Adjust the timing controls to compare asking early with waiting for useful work.

[48-case simulation](docs/results/workflows-notes.md) · [Model experiments](docs/results/model-notes.md) · [External protocol](docs/decisions/0002-external.md)

The experimental SDK and CLI consume **structured requests** with candidate options and explicit simulated grants. They do not access real tools. The optional CPU model ranks supplied candidates and proposes lists in isolated experiments. An exact policy outperformed the learned timing tree on its synthetic grid. The simple disagreement rule made fewer workflow errors than utility optimization. Read the linked results before choosing a policy. A live agent, stable API and public release remain planned.

## Run in VS Code

Open this folder and select `.venv\Scripts\python.exe` as the Python interpreter. Use PowerShell at the repository root. With Python 3.12 and uv installed, set up or refresh dependencies with these commands.

```powershell
$env:UV_CACHE_DIR = "$PWD\.cache\uv"
uv sync --locked --python 3.12 --no-python-downloads  # core + tests
```

After setup, the core benchmarks work offline. No activation script is needed.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m benchmarks.video --output artifacts/replay
```

Open `artifacts/replay/video.md`. Omit `--output` to regenerate the recorded [table](docs/results/video.md) and [JSON](docs/results/video.json). To vary costs, copy [settings](benchmarks/settings.json) and pass `--config path/to/settings.json`. On Linux or macOS use `.venv/bin/python` and `.venv/bin/ruff`. The library targets Python 3.11+, tested locally on 3.12.

## Stateful commands

Run from the project root. The executable installed by uv also works as `python -m clarion_engine.cli`.

```powershell
.\.venv\Scripts\clarion.exe analyze examples/meeting.json
.\.venv\Scripts\clarion.exe replay docs/results/workflows.json calendar/correction/1
.\.venv\Scripts\python.exe -m benchmarks.workflows --output artifacts/replay
```

Replay displays stored events. Regenerating runs exercises the policy again. Use `python -m benchmarks.timing` to regenerate the learned timing experiment and `python -m benchmarks.report` to rebuild the offline explorer from recorded results. The optional report test uses Node with `npm.cmd install --prefix .cache/report-test --cache .cache/npm --ignore-scripts --no-audit --no-fund jsdom@26.1.0` followed by `node scripts/test-report.cjs`.

## Local preview

Start the read-only preview with `.\.venv\Scripts\python.exe -m benchmarks.preview`. Visit http://127.0.0.1:8765/ or use another terminal to evaluate a structured scenario. Stop with Ctrl+C. The server accepts JSON requests up to 16 KiB and 16 options. It binds only to loopback. Do not expose this development server to a network.

```powershell
$request = Get-Content -Raw examples/meeting.json | ConvertFrom-Json
$body = @{request=$request; policy="utility"} | ConvertTo-Json -Depth 6
Invoke-RestMethod -Uri http://127.0.0.1:8765/v1/analyze -Method Post -ContentType application/json -Body $body
```

The API test needs loopback access. Environments that prohibit local sockets can run `python -m pytest -q --ignore=tests/test_preview.py` for the remaining tests.

## Optional local inference

The local dependency group is optional. For a fresh installation, use the following **instead of** the core-only sync, which removes optional packages. Fetch commands download only missing pinned inputs and check their hashes. About 140 MB of model assets are cached. Everything after fetching runs offline.

```powershell
$env:UV_CACHE_DIR = "$PWD\.cache\uv"
uv sync --locked --group local --python 3.12 --no-python-downloads
.\.venv\Scripts\python.exe -m benchmarks.fetch model
.\.venv\Scripts\python.exe -m benchmarks.fetch data
.\.venv\Scripts\python.exe -m benchmarks.workflows --model --output artifacts/replay
.\.venv\Scripts\python.exe -m benchmarks.delegation --output artifacts/new-trial
```

The external runner requires a fresh log path to preserve previous attempts. For intentional regeneration of the tracked local studies run `python -m benchmarks.calibration`, `python -m benchmarks.generation` and `python -m benchmarks.generation --constrained` with the project interpreter. Check the model notes for provenance and limits. Model text is untrusted research data. Never execute it.

## A small decision

```python
from clarion_engine.decision import information

result = information(
    p=(0.5, 0.5),
    losses=((0, 1), (1, 0)),
    channel=((0.75, 0.25), (0.25, 0.75)),
)
print(result.evsi, result.net_value(cost=0.3))
```

The reply reduces expected loss by 0.25. Paying 0.30 for that reduction would increase total cost.

[Mathematics](docs/research/mathematics.md) · [Prior work](docs/research/related_work.md) · [Decision record](docs/decisions/0001-finite-model.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md)
