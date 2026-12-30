# Milestones and acceptance criteria

| Phase | Status | Review gate |
|---|---|---|
| 0 · Foundation | Local setup complete | Primary-source comparison, naming check, locked environment, package, tests and CI definition |
| 1 · Finite decisions | Initial implementation complete | Analytical examples pass, five counts reproduced, six sensitivity factors exercised and replay checked |
| 2 · Stateful simulation | Next after review | 30–50 validated calendar and content scenarios, matched pairs, private simulator state, final-state checks, permission and feasibility tests |
| 3 · Model adapters | Deferred | Optional local provider and deterministic double, invalid-output handling, coverage, deduplication and token accounting |
| 4 · Progressive execution | Deferred | Compare early and deferred asking on validated DAGs. Reject cycles, test authorized reuse and invalidate stale descendants on correction |
| 5 · Policy optimization | Deferred | Compare lookup costs, question ranking, calibration and learned policies to rules on group-held-out scenarios |
| 6 · Evaluation | Deferred | Review external licenses, reproduce compatible baselines, run paired ablations and report uncertainty and failures |
| 7 · Developer tools | Deferred | Stable SDK, CLI, configuration, versioned traces, replay and integration examples |
| 8 · Demonstration | Deferred | Local API and interactive plan, timing and cost comparisons validated against recorded runs |
| 9 · Release readiness | Deferred | Confirm name, licenses, clean installation, documentation and release approval before publication |

Longer term, add document reporting and grow toward 200 validated cases if diversity warrants it. Investigate reinforcement learning only after simpler baselines provide a measurable target.
