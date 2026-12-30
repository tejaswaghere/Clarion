# When is a temporary draft worth redoing?

[Recorded settings](overlap.json) · [Event simulator](../../benchmarks/overlap.py) · [Decision rule](../../src/clarion_engine/timing.py) · [Offline explorer](explorer.html)

**Finding.** In 288 settings allowing provisional drafts, deciding timing and drafting together lowered mean cost from 8.715 to 8.679 compared with deciding them separately. It helped in 26 settings and tied in 262. The separate policy was slightly faster on average and wasted less work. Most of the gain over waiting came from permitting a reversible draft in the first place.

## A case where the choice changes

Suppose shared work takes four time units, a reply takes two and drafting takes two. A quarter of the time, shared work resolves the audience. A question costs four units. The provisional guess is always right in this particular case.

- Without provisional drafting, ask immediately. The reply arrives during shared work. The total cost is 4 + 2 + 4 = 10. Deferring would cost 4 + 2 + 0.75 × (2 + 4) = 10.5.
- With provisional drafting, wait for shared work. If it leaves the audience unresolved, ask and draft in parallel. The total cost is 4 + 2 + 0.75 × 4 = 9.

This is one selected grid point. A wrong guess can erase the advantage. No draft is delivered, and a permission gate excludes provisional work whenever the scenario disallows it.

## Paired results

Each row averages the same 288 settings with permission. Latency and discarded work are in simulated time units. Replacements and questions are expected counts per task. The final cost combines elapsed time, interruption cost and a separate price on wasted computation.

| Strategy | Latency | Questions | Replacements | Discarded time | Cost |
|---|---:|---:|---:|---:|---:|
| Ask early, wait for confirmation | 7.333 | 1.000 | 0 | 0 | 9.833 |
| Defer, wait for confirmation | 8.667 | 0.667 | 0 | 0 | 10.333 |
| Optimize timing only | 7.521 | 0.760 | 0 | 0 | 9.344 |
| Optimize timing first, then drafting | 6.857 | 0.760 | 0.068 | 0.206 | 8.715 |
| Assume the draft never needs correction | 7.030 | 0.708 | 0.194 | 0.681 | 9.094 |
| Optimize both choices together | 6.875 | 0.729 | 0.072 | 0.220 | 8.679 |

In the other 288 settings, permission is absent. All four optimizing policies reduce to the timing-only policy at 9.344 mean cost and zero provisional drafts. There is no optimization benefit from an action the agent cannot take.

## How the simulation works

The [reporting desk](reporting.md) uses only common, authorized synthetic inputs here. Shared work is an aggregate stage with a supplied duration. The provisional audience is regional. A correction means the confirmed audience is finance. This models a mismatch with a tentative preference, with no further changes after confirmation. The simulator branches separately on whether common work resolves the audience and whether the guess is wrong. Both probabilities are known and independent. Early questions are charged even if evidence makes their answer redundant. Once the audience is known, a still-pending redundant reply need not delay completion.

The simulated clock overlaps a pending reply with work. Draft rendering cannot be interrupted. When the confirmed audience differs, the desk invalidates the render, retains common inputs and produces a replacement. Every branch checks the final audience and total. Elapsed time is calculated from the clock and executed renders independently of the planning formula. The tests compare both implementations on every allowed schedule and additional randomized inputs.

The [grid](../../benchmarks/overlap.py) crosses shared duration {1,4}, reply delay {2,6}, draft time {2,5}, resolution probability {0,0.25,0.75}, correction probability {0,0.25,0.75}, question price {1,4}, waste price {0,1} and permission {absent,present}. Probabilities are integrated exactly. These results describe a finite model, with no sampling intervals. The joint strategy minimizes its own specified cost over four schedules. Its advantage is not evidence of field performance. Unknown rates, partial cancellation, correlated replies and variable service times remain open.

Run `python -m benchmarks.overlap` then `python -m benchmarks.report` to rebuild the grid and explorer. The earlier [timing study](workflows-notes.md) assumed early questions always waited for a reply. This experiment lets independent evidence finish sooner, so its absolute costs are not directly comparable.
