# From intent to a decision

The finite world contains mutually exclusive hypotheses h, each with assumed mass p(h). Intent IDs are unique. A duplicate must be reconciled upstream. A missing interpretation has no modeled mass. A zero-weight entry remains in the declared support. Use explicit normalization for weights and strict validation for probabilities (absolute sum tolerance 1e-12).

## Uncertainty

* Shannon entropy in bits is H(p) = −Σ p log₂ p, with zero terms omitted. Normalize by log₂ n for n declared categories, returning zero for one.
* For deterministic action f, P(a) = Σ over h with f(h)=a of p(h). Action entropy is H(P). The largest action mass is max P(a).
* Independent draws disagree with probability D = 1 − Σ P(a)² = 2Σ over i<j of PᵢPⱼ. The pair sum preserves tiny minority probabilities. D differs from the chance the modal choice is wrong, 1 − max P(a).

Example AAB with equal metric priors has 1.585 intent bits, 0.918 action bits, D = 4/9 and modal error 1/3. AAA has the same intent entropy and zero action risk for correct selection.

## Decision rule

Rows of L are eligible actions, columns are intents. L is finite and nonnegative. Risk R(a) = Σ p(h)L(a,h). With utility U = −L, maximizing expected utility minimizes risk. B(p) = min R(a). Ties use the first row. Eligibility must be enforced separately before optimization.

Perfect information has gross value EVPI = B(p) − Σ p(h) min_a L(a,h). A perfect answer need not remove irreducible loss. For equally likely columns and rows (1,6) and (3,2), B = 2.5 and perfect risk = 1.5.

For a channel T with one reply distribution per intent, reply probability m(r) = Σ p(h)T(r|h). Bayes gives p(h|r) = p(h)T(r|h)/m(r). Skip impossible replies. Optimize again after each reply.

* Expected information gain = H(p) − Σ m(r) H(p|r), in bits.
* Gross EVSI = B(p) − Σ m(r) B(p|r). With the same actions, 0 ≤ EVSI ≤ EVPI. A rational agent can ignore a signal and a perfect observer can simulate it.
* Net EVSI = gross EVSI − question cost. The brief includes cost in EVSI. The API returns gross value and subtracts cost once via `net_value`. Ask only for a positive difference, treating relative differences up to 1e-12 as ties. The gain policy uses a 1e-12 bit threshold.

For two equally likely outcomes, unit error and 75% truthful symmetric replies, initial risk is 0.5, residual risk 0.25 and gross EVSI 0.25. A cost of 0.30 rules out asking despite positive gain. In the video task with a perfect response, ask if wrong cost × (1 − max P(a)) exceeds ask cost. If a fraction b of replies independently erase the answer, multiply the benefit by 1 − b.

## Evaluation and calibration

Regret relative to a specified oracle is U(oracle) − U(policy). A free true-intent oracle has zero cost here, so this regret equals expected cost. A fair observable-state oracle instead pays for questions. It is optimal only under the stipulated channel, loss and horizon.

Calibration asks whether predicted frequencies match observed frequencies. Future checks include multiclass Brier score Σ(pᵢ − yᵢ)² per one-hot target, negative log probability of the true intent and bin-weighted absolute accuracy/confidence gaps (ECE). A missing truth gives infinite log loss. Report coverage separately before any smoothing. Use held-out groups and reliability plots. Current priors are synthetic. One-step value ignores future options, dependence between questions, changing intent and the cost of stale state.

## Finite observation budgets

Let V(p,S,k) be the minimum expected remaining cost for belief p, permitted sources S and remaining observation budget k. At zero budget it is the Bayes risk B(p) over permitted terminal actions. Otherwise compare B(p) with each source's price plus the sum over possible observations of their probabilities times V(posterior, S without that source, k-1). The lowest value wins. Ties favor stopping. This assumes a fixed latent intent and conditionally independent single-use sources. The [document evaluation](../results/documents.md) deliberately varies the assumed model separately from the actual one.

## Overlapping clarification and drafting

Use s for shared duration, d for reply delay, b for draft duration, p for the chance of independent resolution, r for the probability a tentative draft is wrong, c for the interruption price, and k for the price of discarded work per time unit. The [overlap experiment](../results/overlap.md) measures prices in equivalent time units.

For an early question, the residual wait w is max(0,d-s) and expected questions q is 1. For a deferred question, w is d and q is 1-p. Without provisional drafting the expected cost is s + b + qc + (1-p)w.

If permitted and w is positive, a provisional draft reduces expected cost by (1-p) times [min(w,b) - rb(1+k)]. The overlap saves min(w,b) on processing the first draft. A correction adds one full replacement after the first render and the answer are both complete. The extra kb charge prices discarded computation separately from elapsed time. Compare all allowed schedules, including the option of waiting. Exact ties prefer confirmed drafting, then deferral.

## Selectively observed corrections

In the [feedback experiment](../results/feedback.md), the state s holds the current regime and an evidence counter. Let d(s) be the probability of actually drafting under the chosen schedule, a the audit probability on skipped tasks and r the hidden correction probability. The label is observed with probability q(s) = d(s) + (1 - d(s)) a. Within each setting the label and selection are conditionally independent given the state.

The simulator assigns masses q(s) r, q(s) (1 - r) and 1 - q(s) to correction, match and missing. For each state and outcome, add its current state mass times the corresponding outcome mass to the successor given by the counter rule. The planner chooses its schedule before this update. Each step costs the schedule expectation plus the review fee times (1 - d(s)) a. The run averages over states and time. A negative break-even fee means that even free extra labels increased expected task cost.
