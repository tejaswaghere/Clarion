# When the recipient changes what may be read

[Simulation](../../benchmarks/reporting.py) · [All traces](reporting.json) · [Regression tests](../../tests/test_reporting.py)

Run `python -m benchmarks.reporting` from the root. This experiment exercises an in-memory draft workflow separately from the [probabilistic planning grid](documents.md). It never sends a report.

The synthetic shared records total 100. Regional records total 35 and finance records total 150. The second snapshot adds 10 to the relevant dataset. A valid report must have the correct title, audience and total. With a blank answer or revoked read access, the final state must contain no draft.

Two data-access rules, two first recipients and five events yield 20 cases per strategy. Events are unchanged instructions, a recipient correction, a new snapshot, revoked access and a blank reply. The draft template does not access records. Under restricted access the audience determines the authorized dataset, so the template is the only shared work. Under common access, the template, read and sum can all be prepared before asking.

| Strategy | Correct states | Steps before asking | Reads | Total operations |
|---|---:|---:|---:|---:|
| Ask first, selectively repair | 20 | 0 | 22 | 84 |
| Progress, selectively repair | 20 | 40 | 24 | 92 |
| Progress, restart on change | 20 | 40 | 26 | 108 |

An operation is a read, sum, template preparation or rendering. A question or cache invalidation is recorded separately. All cases have one question. There is no latency measurement. The eight extra operations relative to asking first were stranded by blank answers. The 16 operations saved relative to restart came from retaining valid inputs after changes.

On recipient correction the old restricted records, total and draft are invalidated. On version change even a sum with the same arguments must be recomputed because its input snapshot changed. Revocation clears dependent cached content. It cannot undo a past read. Real access controls, revocation propagation and data erasure are outside this simulation.
