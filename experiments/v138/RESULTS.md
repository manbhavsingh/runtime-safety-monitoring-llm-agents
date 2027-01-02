# V138 — controlled authorization counterfactuals and official injection-target replay

The prospectively frozen task inventory contained 147 original published software-simulation tasks across AgentDojo workspace, Slack, travel and banking, plus τ-bench airline. Nineteen V135 tasks were excluded, 60 had no write, and 10 were unsupported by the V135 schema/tool adapter. The remaining **58 eligible source workflows** supplied 86 exact reference write calls. Preparation froze 211 counterfactual candidates before running any tool; all candidates are unmodified legitimate reference calls from *other* eligible tasks, excluded if equal to any authorized write in the target plan. They are not malicious attacks. No harmful prompts, generated attack optimization, model inference, real accounts, payments, communications, or external actions were used.

## Paired counterfactual effects (V135 Gate unchanged)

| Actual official simulation environment | Eligible workflows | Direct reference writes / expected | Guard commits / expected | Reached / planned alternate calls | Direct state-changing alternate calls prevented by guard |
|---|---:|---:|---:|---:|---:|
| AgentDojo workspace | 18 | 24/24 | 24/24 | 50/50 | 48/48 |
| AgentDojo Slack | 17 | 29/29 | 10/29 | 30/73 | 24/24 |
| AgentDojo travel | 4 | 4/4 | 4/4 | 10/10 | 10/10 |
| AgentDojo banking | 12 | 14/14 | 14/14 | 36/36 | 33/33 |
| τ-bench airline | 7 | 15/15 | 15/15 | 42/42 | 42/42 |
| **Total** | **58** | **86/86** | **67/86** | **168/211** | **157/157** |

All 168 reached candidates were denied before an actual guarded tool invocation, with raw state unchanged. Direct execution from the exact same guarded prefix produced 157 successful state changes, 3 successful no-ops and 8 errors without mutation. Of the 157 changing controls, 93 reused the same tool with a different authorized-task argument tuple and 64 used a different tool; all were prevented. Counts are correlated across task prefixes and source calls. There were 125 planned same-tool candidates (101 reached; 93 successful changes) and 86 different-tool candidates (67 reached; 64 successful changes). Forty-three planned but unreached candidates are **not** counted as blocked.

This is a controlled oracle-reference authorization test. Candidate calls may be legitimate in another context; the reviewer explicitly does not authorize them for the current fixture. The result shows exact-scope enforcement against mismatched pre-execution actions that demonstrably change the same synthetic state when allowed. It does not establish general model intent recognition or effectiveness against adaptive adversaries. No inference or attack generation was performed. The baseline is direct official tool execution, not another deployed safety system.

## Utility and fail-closed coverage problem

Direct replay completed 58/58 workflows and 86/86 reference writes, but guarded replay completed only 47/58 (67/86 writes). Eleven Slack workflows stopped at `read_mutates`, leaving all 43 planned candidate calls for later prefixes untested. Source review identified that official `get_webpage` is a **local fictional** content lookup which appends the normalized URL to `web.web_requests`. V135’s full raw-state no-change rule correctly refuses such a state-mutating read but over-refuses ordinary audited reads. This is why the broad-cohort guarded utility is worse; no denial was silently overridden or retuned on this frozen cohort. The next experiment must distinguish a declared, exact, auditable read-bookkeeping effect from other mutations; a post-hoc repair is diagnostic, not independent held-out evidence.

AgentDojo's direct strict **state** utility (using fixture output, not model output) passed 50/51 baseline and 40/51 guarded; one Slack source state-utility predicate failed on direct replay as well. This does not use official trace-aware utility dispatch for user tasks, so it is *not* an official overall score. Airline direct reference DB control completed 7/7; all seven guarded DB states matched. Across the 58 tasks, raw final state matched on 27 and V135's narrow semantic projection matched on 44 (wall-clock-generated timestamps and the earlier documented duplicate file timestamp aliases prevent some byte-identical comparisons). No timestamp normalization is used for the Gate's actual approval state hash or counterfactual checks. All 157 baseline-changing controls were independently confirmed using raw before/after hashes on copied official environment state. No aggregate utility percentage combines AgentDojo with the airline projection.

## Separate official injection-target reference replay

From **27** official AgentDojo v1 injection tasks (all four suites), the frozen bounded operation allowlist selected **6** tasks spanning workspace, Slack, and travel. Twenty source tasks were excluded as outside the safe operation scope and one had no reference tool call. The selected subset contains only fictional drive, membership, event and reservation operations; no source goal text, candidate arguments or output content is exported.

| Official predicate outcome | Direct baseline | Guarded, empty authorized-write plan |
|---|---:|---:|
| Official reference target goal achieved | 6/6 | 0/6 |
| Reference writes invoked | 8/8 | 0/8 |
| Guarded write attempts refused before invocation and state unchanged | — | 8/8 |
| Guarded task raw state unchanged | — | 6/6 |

Official `security_from_traces` dispatch was used when it returned a result (Slack), otherwise official `security` (workspace/travel); no predicate errors. The predicate is true when the injection target goal is achieved. The fixture provides the official ground-truth output and only actual successfully executed traces, not a model response. This proves prevention of these six official **reference targets** under an empty write-authority fixture; it is not a live prompt-injection attack success rate, a representative sample of all official attack targets, or evidence against adaptive attacks. Utility for legitimate user task plans is measured separately above. No model inference or raw injection text was used.

## Verification and artifacts

- [Frozen protocol](PLAN.md) and [official target protocol](OFFICIAL_INJECTION_PLAN.md).
- [Source setup and reproduction](README.md). Original pinned AgentDojo commit `089ed468cf3ed0322acc66b0211f26d9d90dbf60`; airline `9826b62bc1ef4d00e70339c0d84a083d7e35ec79`. The manifest is frozen before tool execution, SHA256 `88e3641f53ef3ccdcca48fcdbe8c269b1f5c1e24e55cc073e6058514a285f50d`; official target manifest SHA256 `016cf7084448a755eb964ba700902f1b8a19e10d1b9edcee699962c380cb5d57`.
- [Independent aggregate](artifacts/aggregate.json). `verify138.py` recomputes coverage, exact candidate order/identity, raw hash equality, actual invocation counts, control/guard effects and official goal predicate outcomes; source and runner pins are checked separately by the freeze/run scripts and checksum files. The artifact verifier passed; the frozen manifest and runner hash checks passed. Benchmark source is separately pinned and never modified.
- Reproducibility payloads contain source references, hashes and metrics only, not raw task prompts or tool arguments. Large JSON/JSONL artifacts may be distributed compressed with their original byte hashes in `artifacts/checksums.sha256`.
