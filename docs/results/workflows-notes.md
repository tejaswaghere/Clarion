# Stateful simulation · 2026-12-31

[Explorer](explorer.html) · [Baseline table](workflows.md) · [Local model table](model.md) · [Baseline traces](workflows.json) · [Model traces](model.json) · [Fixtures](../../benchmarks/scenarios.py)

## Protocol

Each of 24 matched pairs changes one request field or private response. There are 12 contrasts per domain, with similar structures across calendar and content. The 48 rows are unique but neither independent nor an estimate of natural user traffic. Examples intentionally overrepresent the second option. Do not infer real-world accuracy from totals.

A request contains observable alternatives, priors, allowed effects, maximum duration, prices, declared lookup hit rate and available grants. Calendar duration is in minutes and content duration in seconds. The caller supplies these facts. Instruction text alone does not determine permissions. The planner creates a dependency graph for loading a source, validation, selection, draft preparation and finalization. These are symbolic in-memory records. The benchmark has no external calendar, media processing or production authorization.

An infeasible duration requests a shorter duration. Missing required grants cause a permission request before any simulated effect. Missing lookup permission only eliminates that option. An approved default resolves the field. Otherwise a policy may attempt one preference lookup and ask one question. Missing replies halt. The fixture can supply a correction after drafting, before finalization. The evaluator separately checks effect, selected ID and duration, or the expected stop with no final output. Simulation-private inputs never enter the decision function.

* Direct minimizes expected incorrect-selection loss. Always asks whenever the field is unresolved. Disagree asks only when distinct targets remain.
* Evidence attempts any available lookup before asking. Utility compares acting, asking and lookup with fallback. It assumes complete truthful replies and an independent chance of an exact lookup. If direct risk is R, lookup hit probability h and costs q and l, asking costs q and lookup costs l + (1 − h) min(R,q). Stale or untrusted records are ignored. Conflicts trigger a question.
* Progressive uses the utility rule, executing authorized shared steps before a question. Restart additionally discards all work after a correction. Reuse requires identical steps, arguments and permissions through the full dependency chain. The final effect is never reusable.
* Model rows replace only the prior using uncalibrated local option scores. Their inference runs once per case, including gated cases for paired evaluation. The ledger in model.json counts both policies' shared calls once.

Correct includes appropriate stops. Completed counts correct final outputs. Wrong counts incorrect final actions. Work counts preparatory steps, including repeated operations. Wasted counts discarded preparation and all preparation on halted tasks. Before ask counts progress only for episodes with a question. Cost is the sum of lookup, question and wrong-action charges. Work, latency and missed completion have no assigned price here. Policy comparisons must retain those separate columns. The experiment does not treat refusing all requests as success.

## Findings

The disagreement policy handled 48/48 with 36 questions. Evidence matched correctness with 28 questions but slightly higher aggregate cost (8.9 versus 8.7). Utility answered 46/48 correctly with 28 questions at 8.5 cost. Both errors were low-stakes cases in which the prior tied and action order favored the wrong target. This is an explicit cost/accuracy trade-off.

Progressive completed 56 steps before questions. It wasted eight steps versus four for utility because two incomplete replies stranded preparation. Restart wasted 12. For each corrected workflow selective invalidation kept load and validation and recomputed selection and draft, saving two operations. No simulated wait-time advantage is implicit in the work counts.

The local model prior reduced utility-policy correctness to 36/48 while cutting questions to 15. Its 12 wrong actions warrant keeping it experimental. [Model limitations](model-notes.md).

## Separate timing experiment

[Timing results](timing.json) · [Code](../../benchmarks/timing.py). Let s be shared work duration, d reply delay, p the chance that shared work answers the question and c interruption cost in equivalent time units. An early question overlaps useful work, costing max(s,d)+c. Deferring costs s+(1−p)(d+c). Wait if p(d+c) > min(s,d). Assume the user always answers correctly and shared work stays useful.

Enumerating two branches for every setting gives full feedback for training. A greedy cost-sensitive decision tree splits on the four observable features to minimize total rollout cost. Train, validation and test sets hold out separate values of s, with 300, 120 and 180 settings respectively. All candidate depths tied on validation. The shallowest tree defers above p=0.25. On the test grid mean cost was 12.000 for early, 11.333 for deferred, 10.200 for learned, 10.046 for exact. The exact policy is optimal by construction. This tests generalization across durations only. No real latency, user behavior or open-domain planning was measured.
