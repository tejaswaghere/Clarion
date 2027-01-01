# English requests in a synthetic workspace

[Protocol](../decisions/0005-language.md) · [Cases](../../benchmarks/language_cases.json) · [First run](language-first.json) · [Revised run](language.json)

The caller provides a short instruction. The router sees only the normalized request. The engine checks the task and permissions, then compares the targets implied by equally weighted candidate interpretations. Two people named Rahul produce different targets. Several metrics can point to the same video. An unrecognized name still requires a question even if the catalog contains only one person.

## What changed

| Router | First development /32 | First challenge /16 | First incorrect drafts /48 | Revised correct /48 | Revised correct after labeled reply /15 |
|---|---:|---:|---:|---:|---:|
| Rules | 32 | 8 | 0 | 48 | 15 |
| SmolLM2 | 12 | 6 | 3 | 20 | 5 |
| MiniLM | 31 | 11 | 0 | 43 | 13 |
| Rules with MiniLM fallback | 32 | 12 | 0 | 48 | 15 |

Correct means the expected initial action and target, plus the right domain for supported tasks. For unsupported tasks, blocking suffices. It does not score draft wording, completeness or the quality of clarification questions. The reply column requires both a correct initial question and the expected final target. Route accuracy is separate. For example, a canceled meeting can route to calendar and still be correctly blocked.

SmolLM2 proposed meetings for three sales requests. The revised engine blocks conflicting domain evidence. We expanded rules for conversational meeting terms, uploads, turnover and watch time after inspecting the first run. All revised routers produced zero incorrect initial drafts in these fixtures. The rules and hybrid tied. The hybrid spent six inference calls and 50 input tokens in addition to encoding twelve reference phrases. Keep rules as the default.

Both sets are hand-authored regression material. The revised scores include tuning on the challenge set. The first JSON preserves observations before tuning. Current code reproduces the revised protocol. No result here establishes accuracy on independent user traffic.

## Limits

The grammar is narrow. It can miss negation, unfamiliar names, operations and unsupported constraints. A draft is a short description. Dates, time zones, reporting periods and clip boundaries are not resolved. The catalog contains one fixed analytics snapshot. Shared steps are suggestions. No calendar, file, mail or video service is connected. Replies select from the supported workspace and cannot grant access. Model scores are label probabilities or cosine similarities. Candidate weights are synthetic and uniform.

## Independent wording

Use `python -m benchmarks.phrasing` before looking at the regression prompts. The ten situations specify goals. Supply one natural English instruction for each. Use fictional details only. The collector withholds predictions until all ten are present. It writes the list to `artifacts/phrasing.json` and reuses that file on subsequent runs. To start a separate batch, use a fresh path such as `--batch artifacts/second.json`. No prompts are uploaded.

The terminal report omits request text. The `correct` count covers ten initial decisions. The `answered` count covers three scripted follow-ups. A wrong draft includes an incorrect domain even if the chosen name matches. Compare on identical input with `--router hybrid` after the optional setup in the [reproduction guide](../guides/reproduce.md). Check any failures against the original goal before changing the parser. A writer can accidentally change the task.

A new writer supplies independent wording only. The ten underlying situations, expected targets and scripted replies are developer-defined. Reusing the same writer or editing prompts after seeing scores limits what the results can establish. Keep first attempts separate from later debugging. This small exercise cannot estimate production accuracy.
