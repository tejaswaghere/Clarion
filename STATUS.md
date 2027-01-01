# Status · 2027-01-01

The [English draft experiment](docs/results/language.md) is available through the SDK, `clarion ask` and the localhost explorer. The rules and hybrid tied after tuning. First-pass failures remain archived. The ten-situation [wording exercise](docs/results/language.md#independent-wording) is ready for an independent writer.

Development on [main](https://github.com/tejaswaghere/Clarion) with GitHub Actions checks on pushes and pull requests. The finite library, paired simulation, model adapter, dependency planner and experimental CLI are operational. Offline replay includes 48 stateful cases and 9 policy variants. [Explorer](docs/results/explorer.html) · [Results](docs/results/workflows-notes.md) · [Model failures](docs/results/model-notes.md). The original [video regression](docs/results/video.md) remains unchanged.

The disagreement rule handled 48/48 simulated outcomes. Progressive handled 46/48, saved four work steps versus restart and wasted four more than waiting for answers before preparing. The optional model supplied unreliable priors. Its constrained generation got only one of eight exact sets. No evidence supports production use.

Windows, Python 3.12.10, uv 0.12.23, i7-10700F, 16 GiB RAM, GTX 1050 Ti unused. Dependencies and model cache on D. Local pytest with loopback access passed 134 tests, Ruff passed, wheel built. Report logic tested with jsdom across 432 episodes. The interactive browser host was unavailable for visual verification. See the Actions tab for hosted CI status.

The [document grid](docs/results/documents.md) covers noisy evidence, unlisted recipients and blank replies. The installed planner and CLI support up to three single-use observations. A separate [reporting experiment](docs/results/reporting.md) checks 20 audience and snapshot cases per strategy. Restricted records wait for an audience. The three protocols are evaluated separately.

The [timing and correction study](docs/results/overlap.md) connects the report desk to a simulated reply clock. All 576 settings are available in the explorer. Joint optimization lowered cost only slightly compared with the separate decisions. The simpler approach had lower mean latency. Apache 2.0 license metadata and contents are verified in the wheel and source archive on CI.

[History sensitivity](docs/results/history.md) tests estimated correction rates. Stale histories can make provisional work more expensive than a timing-only policy. The [online feedback study](docs/results/feedback.md) shows how skipped drafts can conceal a decline in correction rates. The explorer includes a review cost calculator.

## Resume

```powershell
Set-Location D:\Clarion
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\clarion.exe analyze examples/meeting.json
.\.venv\Scripts\clarion.exe replay docs/results/workflows.json calendar/correction/1
```

See [README](README.md) for inference, checks and replay. Future research should hold out entire task templates and domains, add unseen interpretations, test varying evidence reliability and compare another model under a fixed compute budget. Current tools simulate records and consume predeclared options. A production tool adapter, broad language support, stable API and public release remain deferred. Original code uses [Apache 2.0](LICENSE). Confirm final naming and publication intent before a package release.
