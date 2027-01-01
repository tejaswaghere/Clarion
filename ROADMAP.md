# Milestones and acceptance criteria

| Phase | Status | Review gate |
|---|---|---|
| 0 · Foundation | Local setup complete | Primary-source comparison, naming check, locked environment, package, tests and CI definition |
| 1 · Finite decisions | Initial implementation complete | Analytical examples pass, five counts reproduced, six sensitivity factors exercised and replay checked |
| 2 · Stateful simulation | 48 cases tested | 30–50 validated calendar and content scenarios, matched pairs, private simulator state, final-state checks, permission and feasibility tests |
| 3 · Model adapters | Local scorer and constrained decoder tested | Optional local provider and deterministic double, invalid-output handling, coverage, deduplication and token accounting |
| 4 · Progressive execution | Shared work and repair tested | Compare early and deferred asking on validated DAGs. Reject cycles, test authorized reuse and invalidate stale descendants on correction |
| 5 · Policy optimization | Timing, repair and online feedback shifts tested | Compare lookup costs, question ranking, calibration and learned policies to rules on group-held-out scenarios |
| 6 · Evaluation | One external protocol tested | Review external licenses, reproduce compatible baselines, run paired ablations and report uncertainty and failures |
| 7 · Developer tools | English SDK, CLI and replay tested | Stable SDK, CLI, configuration, versioned traces, replay and integration examples |
| 8 · Demonstration | Local draft form, API and offline explorer tested | Local API and interactive plan, timing and cost comparisons validated against recorded runs |
| 9 · Release readiness | Apache 2.0 selected | Confirm name, third-party terms, clean installation, documentation and release approval before publication |

The document decision grid and stateful access fixtures are operational. Grow toward 200 validated cases if diversity warrants it. Investigate reinforcement learning only after simpler baselines provide a measurable target.
