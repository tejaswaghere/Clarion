# Working in Clarion

Read PROJECT_CONTEXT.md, STATUS.md, ROADMAP.md and the current request before changes. The owner authorizes routine pushes of tested milestones to https://github.com/tejaswaghere/Clarion on main. Verify the destination and identities, preserve history and avoid force pushes. Follow the user's scope for later work.

* Use installed Python 3.12 and uv with project-local cache and environment as in README.md. Prefer D for generated assets on this machine. Avoid global configuration, redundant interpreters and large downloads.
* Run `.\.venv\Scripts\python.exe -m pytest -q`, `.\.venv\Scripts\ruff.exe check .` and `.\.venv\Scripts\ruff.exe format --check .`. Run benchmarks as modules from the root. Regenerate recorded results only for intentional changes and review deltas.
* Keep the installed math library independent of experiments. Add typed, tested functions for concrete needs. Keep evaluator labels and future replies out of policy inputs. Validate probabilities and distinguish synthetic beliefs from calibrated estimates.
* Use controlled simulations. Authorization and feasibility are independent gates. Never execute generated code or use real external actions for tests. No paid services, publication, pushes, external messages or unrelated project access without explicit permission.
* Update STATUS.md, README.md, ROADMAP.md, decision records and experiment notes when relevant. Link numerical claims to actual runs. Record negative results and attribution. Avoid novelty claims without evidence.
* For commits to Tejas Waghere's own projects use Tejas Waghere <177779075+tejaswaghere@users.noreply.github.com> as author and committer. Verify both with `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` before committing. Preserve existing contributors and history. No assistant trailers or tool attribution. Ask if ownership or account is unclear.
