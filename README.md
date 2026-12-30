# Clarion

*AI agents that know when to ask and when to act.*

Clarion is a working name for a local decision-theory experiment. Suppose “best video” could mean most views, shares or watch time. If the same video wins all three, identifying the user's metric provides information but cannot improve selection.

**Implemented** — a dependency-free Python library for finite decisions, seven experimental policies and a reproducible simulator. [The uniform run](docs/results/video.md) selected correctly in all 81 cases with 72 questions by comparing all winners. A cost-aware rule tied it. [See when the policies diverge](docs/results/analysis.md).

**Planned** — stateful mock tools, independent permission checks, intent generation, progressive work and plan repair. There is no live agent, model integration or frontend. This is unpublished research software.

## Run in VS Code

Open this folder and select `.venv\Scripts\python.exe` as the Python interpreter. Use PowerShell at the repository root. With Python 3.12 and uv installed, set up or refresh dependencies with these commands.

```powershell
$env:UV_CACHE_DIR = "$PWD\.cache\uv"
uv sync --locked --python 3.12 --no-python-downloads
```

The existing environment works offline. No activation script is needed.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m benchmarks.video --output artifacts/replay
```

Open `artifacts/replay/video.md`. Omit `--output` to regenerate the recorded [table](docs/results/video.md) and [JSON](docs/results/video.json). To vary costs, copy [settings](benchmarks/settings.json) and pass `--config path/to/settings.json`. On Linux or macOS use `.venv/bin/python` and `.venv/bin/ruff`. The library targets Python 3.11+, tested locally on 3.12.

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
