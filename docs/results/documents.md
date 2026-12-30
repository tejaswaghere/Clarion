# Should the agent trust the directory?

[Recorded grid](documents.json) · [Simulator](../../benchmarks/documents.py) · [Planner](../../src/clarion_engine/sequential.py) · [CLI example](../../examples/report.json)

A synthetic report can be prepared for the regional team, prepared for finance or held. No documents are loaded or sent. The intended recipient can be absent from both options. The simulation evaluates decisions about which draft to prepare. It does not test report quality or the ability to discover new contacts.

## Protocol

Enumerate 108 equally weighted settings. The chance of an unlisted recipient is 0, 0.1 or 0.3. Among listed recipients the prior is 75% regional and 25% finance. Looking up a preference costs 0.04 and fails to return a result 20% of the time. Among hits about a listed recipient, accuracy is 55%, 80% or 98%. An unlisted recipient produces either listed answer with equal probability on a hit. A question costs 0.1, 0.35 or 0.7. It gives the correct category or is blank, with blank probability 0 or 0.5.

A correct draft costs zero, an incorrect draft costs 1 or 4. Holding costs 0.6 if a listed recipient exists and zero otherwise. Costs are synthetic. Observations are conditionally independent given the recipient. A miss or blank consumes a source. The planner receives assumed probabilities and losses, never the private recipient. The evaluator integrates all possible private recipients and observations using the actual channel, including outcomes the planner did not anticipate. Unexpected replies halt the simulation with a hold. All settings permit draft preparation, directory access, asking and holding. Separate tests check permission removal.

## Results

| Model | Mean cost | Questions/task | Lookups/task | Correct draft | Wrong draft | Hold |
|---|---:|---:|---:|---:|---:|---:|
| No observations | 0.4258 | 0 | 0 | 23.75% | 9.58% | 66.67% |
| Question available, no directory | 0.3366 | 0.4444 | 0 | 48.65% | 7.19% | 44.17% |
| At most one observation | 0.3023 | 0.3981 | 0.2593 | 56.90% | 7.01% | 36.09% |
| At most two observations | 0.2986 | 0.3990 | 0.3241 | 58.44% | 6.79% | 34.77% |
| Assume all recipients listed | 0.3687 | 0.3128 | 0.4861 | 66.18% | 13.77% | 20.04% |
| Assume 99% directory accuracy | 0.4062 | 0.3053 | 0.6944 | 60.12% | 12.81% | 27.06% |

Holds include correct abstentions and missed completions. The closed-set policy makes more correct drafts and roughly twice as many mistakes as the correctly specified two-step policy. Its unsupported replies occur on 3.56% of tasks. Giving the planner the true model is an oracle assumption about distributions. Operational use would require estimating those quantities independently.

A second observation improved expected cost in only 14 settings and tied in 94. It increased average acquisition frequency. Overestimating directory accuracy increased cost in 46 settings. These are paired exact expectations under a finite grid with no sampling uncertainty. The choices of priors and prices determine their relevance.

## One trace

With no unlisted contacts, an 80% accurate directory, a 50% blank rate, a 0.1 question charge and 4 per error, ask first. If the reply is blank, look up the preference. A regional hit raises its probability to 92.31%, enough to draft. A finance hit raises finance to only 57.14%, so hold. One-step expected cost is 0.4 and two-step expected cost is 0.344. The CLI can replay either branch without accessing private data.

Run `python -m benchmarks.documents` from the repository root to regenerate the JSON. Use `clarion plan examples/report.json --observe ask=blank --observe lookup=finance` to inspect the hold.
