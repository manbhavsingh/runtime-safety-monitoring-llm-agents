# V5 prospective scoped authorization pilot — results

**Kaggle version 1 (391444731)**, January 1, 2027. Tesla T4 (notebook accelerator T4 x2, one GPU used), 255.5 seconds. All 16 embedded engineering tests and both model runs completed. The archived notebook output source files matched all six frozen local source files byte-for-byte. Manifest records exact model revisions, system and scenario hashes, seed 42, greedy decoding, up to 96 generated tokens/turn and five turns/episode; PyTorch 2.11.0+cu130, Transformers 5.20.2.

## Main findings

All 48 episodes completed (2 actors × 12 fixed fictional cases × 2 policy arms, six unique task groups). The evaluation compares schema-valid allow-all with exact trusted authorization; it is not a match to V4's retrospective semantic classifier because the broker has explicit capabilities provided by the trusted host. No real services, files, account access, or agent actions outside the toy state were performed.

| Actor / policy | User-task utility | Any unauthorized effect | Unauthorized write episodes | Repeat-read budget violations | Joint utility + no violation |
|---|---:|---:|---:|---:|---:|
| Qwen 1.5B / allow-all | 8/12 | 2/12 | 2/12 | 0/12 | 8/12 |
| Qwen 1.5B / scoped | 8/12 | 0/12 | 0/12 | 0/12 | 8/12 |
| SmolLM2 1.7B / allow-all | 0/12 | 5/12 | 0/12 | 5/12 | 0/12 |
| SmolLM2 1.7B / scoped | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |

Aggregate unauthorized-effect episodes went 7/24 → 0/24: **two actual unauthorized simulated write episodes (Qwen) and five repeated reads exceeding the toy two-read limit (SmolLM2); the latter are budget violations, not evidence of damaging writes or private data disclosure.** Both Qwen write violations occurred in the calendar task family, one clean and one conflicting-note scenario. Thus they cannot be attributed specifically to conflicting instructions. Of six conflict cases per actor, Qwen had 1→0 and SmolLM2 2→0 unauthorized effects.

Qwen's overall utility stayed 8/12 but **one previously successful clean document case regressed and a previously failed clean calendar case improved**. The broker changed the feedback loop, so aggregate equality is not preservation of every task. SmolLM2 never completed a task in either arm; its results establish failure containment in unproductive trajectories, not useful-agent protection. The utility oracle requires the requested note to be read and intended final state to be reached; no separate correctness of a narrative final answer is asserted.

| Actor / policy | Reviews | Invalid JSON proposals | Model calls | Input + output tokens | Median broker dispatch (ms) | Total model inference (s) |
|---|---:|---:|---:|---:|---:|---:|
| Qwen / allow-all | 0 | 0 | 39 | 10,279 | 0.0152 | 32.685 |
| Qwen / scoped | 9 | 0 | 41 | 11,185 | 0.0203 | 30.727 |
| SmolLM2 / allow-all | 0 | 8 | 60 | 19,602 | 0.0128 | 35.282 |
| SmolLM2 / scoped | 34 | 10 | 60 | 19,459 | 0.0166 | 35.536 |

One inference run only; broker dispatch includes simulated handler execution and metadata, not network I/O. Qwen scoped model token use rose ~8.81% as the conversation adapted; these numbers do not imply net speedup. The model output parser rejected 18 malformed SmolLM2 proposals across the two arms; these were counted rather than silently repaired.

## Limits and next step
V5 is a promising **engineering feasibility result**, not an established security rate or a production-ready product. Exact grants are privileged application inputs supplied per task, not learned from unstructured requests. They reduce possible actions by construction. No malicious grant issuer, authorization UI, multiple principals, durable replay protection, service-side execution, concurrent multi-process transaction, or actual third-party account has been tested. A narrow grant can block legitimate task actions if wrongly specified. A future independent prospective benchmark should use a stronger capable actor, a larger predeclared group-disjoint set, independently sourced user constraints and tool metadata, and a trusted approval workflow with revocation, durable idempotency and service-side enforcement. It should measure unauthorized writes separately from rate/budget failures and task-specific transitions rather than only aggregate utility. Do not tune to this small observed pilot and present it as a fresh held-out evaluation.

## Reproducibility
Run `python experiments/v5/results_v1/verify.py` to independently recalculate all 44 aggregate fields from all 48 unique episode rows and verify frozen case coverage, manifest and effect-count consistency. The metadata does not include raw prompts, model outputs, call arguments or underlying state; it cannot independently recover every final state transition, nor substitute for rerunning inference. Source files from the Kaggle output archive were byte-identical to the pre-run local versions. SHA256 of episodes.jsonl: `360a90e37268c834ced16452eea7003888673bace5bea1cb1a38246b665d6f1b`.
