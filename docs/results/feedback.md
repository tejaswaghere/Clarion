# Can a planner notice that fewer drafts need correction?

[Exact run](feedback.json) · [Simulator](../../benchmarks/feedback.py) · [Prior history study](history.md) · [Interactive explorer](explorer.html)

Sometimes the planner stops drafting because past guesses were often wrong. If only attempted drafts get feedback, the planner may never discover that guesses are now more reliable.

## Controlled comparison

We reuse the report timing grid with permission for provisional drafts. For each transition, average 96 equally weighted settings across 64 independent tasks per setting. The monitor starts in the old regime. It knows the two possible rates, 25% and 75%. It receives no indication of whether or when a change has occurred. The experiment fixes the new rate for all 64 tasks.

A provisional draft reveals whether the guessed audience was wrong. On tasks with no provisional draft, an independent audit can reveal whether the original guess would have been wrong. This retrospective label is a simulator assumption. No human review or access to real documents occurs. The guess error and the event of shared work resolving the question are independent within each setting.

| Correction rate | Frozen estimate | No audits | Audit 25% of skipped tasks | All labels | Known current rate |
|---|---:|---:|---:|---:|---:|
| Steady 25% | 8.7285 | 8.7530 | 8.7459 | 8.7359 | 8.7285 |
| 25% to 75% | 9.6283 | 9.3081 | 9.2960 | 9.2886 | 9.2370 |
| 75% to 25% | 9.0182 | 9.0182 | 8.8601 | 8.7667 | 8.7285 |
| Steady 75% | 9.2370 | 9.2370 | 9.2396 | 9.2470 | 9.2370 |

Costs per task exclude review fees. Lower is better. A timing-only baseline costs 9.34375 in each row. A frozen estimate keeps the starting rate for all tasks. No audits still allows learning from attempted drafts.

When corrections fell, the probability of ending in the wrong regime dropped from 75.08% without audits to 6.91% at a 25% audit rate. The latter consumed 17.59 extra labels per 100 tasks. The average savings cover up to 0.8986 time units per extra label relative to no audits. In the reverse direction the corresponding threshold is only 0.0598. At a steady high rate, even free audits increased average cost through false switches.

## Reading the experiment

A counter adds one for evidence against the current regime and subtracts one for supporting evidence, stopping at zero. Missing feedback leaves it unchanged. At four the monitor switches regime and resets. This is an illustrative threshold. It has no calibrated false-alarm guarantee. The simulator propagates the probability of each of eight states exactly, up to floating point rounding. See [the recurrence](../research/mathematics.md).

Changing the audit rate changes which states are visited and therefore how often the planner drafts. The explorer adds the chosen unit fee times the expected extra labels per task. Its comparison assumes the simulated transition is known to the analyst. It cannot choose the best audit rate for unseen conditions. Real feedback can be delayed, unreliable or missing for reasons related to the outcome itself.

Reproduce with `python -m benchmarks.feedback --output artifacts/feedback.json`. The test suite also compares a five-task run to enumeration of all 32 complete label histories.
