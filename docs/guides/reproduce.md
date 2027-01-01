# Reproducing the experiments

Start from the root of a local clone. [Return to the project](../../README.md).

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

Open `artifacts/replay/video.md`. Omit `--output` to regenerate the recorded [table](../results/video.md) and [JSON](../results/video.json). To vary costs, copy [settings](../../benchmarks/settings.json) and pass `--config path/to/settings.json`. On Linux or macOS use `.venv/bin/python` and `.venv/bin/ruff`. The library targets Python 3.11+, tested locally on 3.12 and on hosted Linux with 3.11 and 3.12.

## Document experiments

Run these in the environment created above. Both commands intentionally regenerate tracked JSON results.

```powershell
.\.venv\Scripts\python.exe -m benchmarks.documents
.\.venv\Scripts\python.exe -m benchmarks.reporting
```

## Joint timing and drafting

Run these commands from the repository root to regenerate the timing grid and offline explorer. The report reads the stored workflow, model and overlap results. Model weights are unnecessary.

```powershell
.\.venv\Scripts\python.exe -m benchmarks.overlap
.\.venv\Scripts\python.exe -m benchmarks.report
```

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

## English routing

The default rules require no model. To reproduce [the revised comparison](../results/language.md), use the repository root and opt into both pinned model downloads. Cached artifacts are checked against the committed hashes.

```sh
uv sync --locked --group local --python 3.12
uv run --no-sync python -m benchmarks.fetch minilm
uv run --no-sync python -m benchmarks.fetch model
uv run --no-sync clarion ask "Prepare a meeting with Rahul" --router hybrid
uv run --no-sync python -m benchmarks.language --output artifacts/language.json
```

The MiniLM export targets AVX2 CPUs. The model files stay under `.cache/research`. Floating point similarities can vary by host. Tests replay recorded route decisions and independently recompute the rules baseline without model dependencies.
