# Status · 2026-12-30

Phase 0 and initial Phase 1 ready for review. Local Git repository on main, no remote. Python 3.12.10, uv 0.12.23 and Git 2.52.0 on Windows. Intel i7-10700F, 16 logical processors, about 16 GiB RAM and GTX 1050 Ti with 4 GiB VRAM. Initial free space about 10.3 GiB on C and 63 GiB on D. Python 3.13 and 3.14 also detected. No Ollama or llama-cli command detected. Project environment and uv cache on D. No model needed.

Implemented validated finite probabilities, entropy, action aggregation, disagreement, minimum loss and Bayesian observations. Seven policies, nine configurations, 81 enumerated tasks each. [Results](docs/results/video.md) and [limitations](docs/results/analysis.md). Original correct counts 45, 51, 81, 75, 81 with 0, 0, 81, 54, 72 questions respectively. Local pytest passed 37 tests including property checks and deterministic replay. Ruff checks passed. Hosted CI has not run.

## Resume in PowerShell

```powershell
Set-Location D:\Clarion
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m benchmarks.video --output artifacts/replay
```

See README.md to restore dependencies. Current limits include synthetic priors, a single question, exact video identity and no execution or authorization layer. Naming, release license, realistic cost estimation and external benchmark compatibility remain open.

After review, define a Phase 2 scenario schema separating observable state, private intent and evaluator-only targets. Begin with calendar pairs varying duplicate contacts, lookup availability, invitation permission and impossible durations one factor at a time. Specify allowed final states before writing mock tools. Test failed lookups, invalid arguments, incomplete replies and unchanged state on blocked calls. Add matched content cases and expand per ROADMAP.md.
