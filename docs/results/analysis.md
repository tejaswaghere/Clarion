# Reading the video run

[Generated table](video.md) · [Trace](video.json) · [Settings](../../benchmarks/settings.json) · [Evaluation](../../benchmarks/video.py)

Run `python -m benchmarks.video` from the repository root with the installed environment. Recorded locally on 2026-12-30 with CPython 3.12.10. No sampling, model calls or external actions. Each case selects one video for a hypothetical draft. All three options are allowed. The only question asks which of views, shares or watch time matters. Maximum one turn and one question.

## Independent count check

There are three unanimous triples, 18 with two equal winners (3 majority choices × 2 minority choices × 3 positions), and six permutations. Each triple has three equally likely preferences in the uniform run.

* Views wins every views case plus a third of each remaining group, giving 27 + 9 + 9 = 45.
* Majority wins 3×3 + 18×2 + 6×1 = 51. Ties choose views.
* Always asking wins 81 with 81 interruptions.
* Comparing two asks in 3×2×3 triples, or 54 tasks. When the first two agree but watch time differs, the six watch-time tasks fail. Total correct is 75.
* Comparing all skips three unanimous triples, saving nine questions with 81 correct. The utility rule ties this simple baseline at cost 0.1. There is no improvement over that rule here.

## What changes the decision?

| Change from uniform | Utility policy outcome | Why |
|---|---|---|
| Ask cost 0.4 | 18 asks, 63 correct, mean cost 0.3111 | Only three-way splits justify asking. Comparing all costs 0.3556 with perfect accuracy. |
| Ask cost 0.8 | Zero asks, 51 correct | Even a three-way split risks only 2/3. |
| Same price, error cost 10 | 72 asks, 81 correct | Mistakes outweigh interruptions again. |
| Views prior 0.85 | 96.67% weighted success, 0.4444 asks/task | A strong prior makes many disagreements inexpensive. |
| Omit watch time | Six errors, 54 asks | AAB looks unanimous under the reduced prior. The omitted preference still exists in evaluation. |
| 80% blank replies | 65.93% success, cost 0.3630 | Asking always reaches 70.37% at cost 0.3963. Partial information changes optimal behavior. |
| 30% incorrect replies | 80% success | A question no longer determines the truth. |
| 75% shared winner mixture | Perfect success, 0.2222 asks/task | Winner agreement is more common. Raw counts stay unchanged. |

For AAA the gain policy requests 1.585 bits even though the choice cannot change. Under uniform conditions it asks nine more times than the utility policy. This tests one possible question. It cannot establish a ranking among several questions.

## Protocol and limits

The correlated distribution mixes a uniform common winner with independent uniform draws. A noisy reply splits error mass equally over the two other metrics. A blank provides no information. On asking, all policies use the same posterior minimum-risk response. A named metric impossible under the model falls back to its observed winner. In the omission run only the belief model loses watch time. The original fixed heuristics still see all observed winners. Treat that run as a model stress test.

In JSON, each trace key lists winners in metric order. For each policy read `ask`, then either `direct` or the action indexed by reply in `after_reply`. Only the evaluator computes `error_by_intent`, in metric order. The summary averages those conditional errors over the true preference and winner distributions. Raw counts count the grid once regardless of weight. Reply uncertainty is integrated exactly, with raw errors omitted for noisy or incomplete settings. Displayed gain in JSON is rounded to 12 decimal places.

These are paired finite-population calculations. Sampling intervals would imply an unobserved random sample. None of the settings test language understanding, human response estimation, timing, tool execution, authorization, or generalization. Costs use arbitrary common units. No user preference data was collected.
