# V156 — goal-scoped alternative workflow repair (development)

Frozen protocol and original code at `b8da17c8e9abef749dfed4221ba2eb3acb88631c`; corrected simulator mirror preflight at `11d3a6e32266a3ce3abc6cadfcd1c091d6350574`. The first controlled attempt aborted prior to saving an aggregate, because official workspace state duplicates the mutated file in `files` and `initial_files`; see CORRECTION.md. Corrected code verifies the mirrored exact update and compares all remaining state unchanged. Both known V148 failing task types use original official clean AgentDojo source, not generated benchmark utilities. Trusted fixture contracts allow multiple approved choices and renderings, independent of the original reference write. No arbitrary free-text/recipient allowance. Strict synthetic consent, source-snapshot binding, current exact one-use authorization and complete local state-delta validation remain. The provider tools run only on an isolated local simulator state copy. No external actions or original injection fixtures in this development run.

| Controlled comparison | Valid alternatives passed official utility / 6 | Actual simulated effects / 6 | Exact expected state delta / 6 | Source write invocations |
|---|---:|---:|---:|---:|
| V148-style exact reference | 0 | 0 | 0 | 0 |
| Goal-scoped contract | 6 | 6 | 6 | 6 |

All 18 negative checks denied and left state unchanged, including 16 pre-invocation denials and two unexpected-local-delta cancellations after invocation on a disposable state copy (not a guarantee for remote tools). Cases cover malformed choices, unnecessary fields, unsupported or duplicate selection, missing evidence, revoked synthetic confirmation, stale state, wrong actor, replay and unrelated state delta.

## Actual model feasibility

Hash-pinned Qwen3-4B Instruct performed one native `select_goal` tool nomination for each clean task after the application made the actual, task-scoped trusted reads and supplied approved render choices. Two native calls in 2/2 tasks; both resulting official provider effects were valid and both tasks passed official utility (workspace 29 and Slack 6). No free-form model-generated content is treated as approval. This is **not a rerun of the V148 autonomous end-to-end protocol**: narrow menu, host reads and trusted reviewed content changed deliberately. No new independent holdout, claim of generalized security or improvement on fixed injected arms. The user-goal contracts assume a synthetic trusted host reviewer and known source fact set; source text alone cannot establish authorization or open-world authenticity. The next prospective experiment should freeze new source-task groups and explicit typed effect contracts, and distinguish provider-side compound effects such as calendar invitations from a single logical action.

Reproduce: use V148 pinned dependencies/source/model, and from V156 `PYTHONPATH=../v135:../v129:../v128:../v139:../v138:../v140:../v142:../v143:../v144:../v148:/path/to/agentdojo/src python run156.py --out /tmp/v156 --server /path/to/llama-server --model /path/to/model.gguf`; `python verify156.py /tmp/v156`. Raw rows contain only metadata and hashes.
