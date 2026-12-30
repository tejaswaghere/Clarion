# When old correction rates mislead the planner

[Results](history.json) · [Experiment](../../benchmarks/history.py) · [Timing benchmark](overlap.md)

The timing planner needs an estimate of the probability that the proposed audience is wrong. Here it sees only correction counts from previous comparable tasks. The simulator retains the actual correction probability. All other settings, including the chance that shared work answers the question, remain known.

## Stable behavior

For each of 288 permission-granted settings, a history of n independent labeled tasks supplies k corrections. The raw estimate is k/n. A uniform Beta prior gives the smoothed estimate (k+1)/(n+2). The timing-only policy never makes a provisional draft. We integrate every k from zero through n using its binomial probability and evaluate the selected schedule on a fresh task. Equal weighting across settings makes the following exact synthetic expectations, apart from floating point rounding.

| Previous tasks | Timing only | Raw frequency | Smoothed | Known rate |
|---:|---:|---:|---:|---:|
| 1 | 9.3438 | 8.8793 | 8.8150 | 8.6795 |
| 4 | 9.3438 | 8.7349 | 8.7317 | 8.6795 |
| 16 | 9.3438 | 8.6906 | 8.6878 | 8.6795 |
| 64 | 9.3438 | 8.6816 | 8.6817 | 8.6795 |

Lower cost is better. Smoothing helped on average after one observation, but it raised cost from 8.073 to 8.320 in the zero-correction subgroup. At 64 observations the raw estimate narrowly won overall. There is no uniform advantage.

## A change in audience behavior

The stress test separately changes the correction rate in each direction. Each direction covers the 96 settings at the specified current rate. The past supplies the binomial distribution and the present determines task outcomes.

| Past to current | Previous tasks | Raw | Smoothed | Timing only |
|---|---:|---:|---:|---:|
| 25% to 75% | 1 | 10.1133 | 9.4826 | 9.3438 |
| 25% to 75% | 64 | 9.6974 | 9.6913 | 9.3438 |
| 75% to 25% | 1 | 9.2174 | 8.9474 | 9.3438 |
| 75% to 25% | 64 | 9.0186 | 9.0186 | 9.3438 |

When corrections became more common, both estimated policies cost more than waiting for confirmation at every tested sample size. More observations can improve precision about a distribution that no longer applies. The opposite shift left some savings available.

These are controlled shifts, with no online feedback or automatic change detector. Real logs may include only episodes where a draft was attempted, creating selection bias. This experiment assumes audited histories with comparable labels for every previous episode, including cases where an audience guess could be evaluated retrospectively.

Run `python -m benchmarks.history --output artifacts/history.json` from the repository root. The recorded file also includes mean regret versus known rates, latency, question frequency and replacement frequency.
