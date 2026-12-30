# Project context

Tejas Waghere is building an inspectable, model-agnostic research framework for agents handling incomplete instructions. The long-term product is a Python SDK with benchmark, replay and comparison tools, followed by an interactive demo. Maintain a CPU-only path and optional model providers.

The central question is when to interrupt someone if several intents imply common work. A phrase can be ambiguous while every plausible intent yields the same acceptable result. Model uncertainty, missing specifications and missing evidence have different causes. Agreement can also reflect missing candidates. Neither confidence nor positive utility gives permission. Infeasible constraints may require approved relaxation.

The [math](docs/research/mathematics.md) distinguishes intent entropy, action disagreement, risk, perfect information and noisy sample information. [Research notes](docs/research/related_work.md) cover SAGE-Agent, REVOIR, DIVA, intervention timing and related work. The proposed experiment combines timing with dependency tracking, measuring useful progress and stale results after corrections. No novelty or performance advantage has been established.

Clarion is the working name of the public GitHub repository. MARCH uses CLARION and PyPI already has clarion. Use clarion_engine temporarily. Consider AskFrontier or IntentTrellis after another name availability check. The owner selected [Apache 2.0](LICENSE) for the original code. Do not publish packages without separate authorization.

The first controlled stateful runs are documented in [simulation results](docs/results/workflows-notes.md). Optional SmolLM2 scoring and structured generation showed order sensitivity and poor semantic accuracy. Explicit permission gates remain independent. Further work should emphasize missing hypotheses, robustness to evidence errors and generalization beyond the two matched domains.
