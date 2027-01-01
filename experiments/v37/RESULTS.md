# V37: actual multi-turn resource policy and workflow evaluation

[Private Kaggle run 391575074](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v37-multi-step-workflow?scriptVersionId=391575074) completed successfully in 380.5 seconds, two T4 GPUs. Pinned Qwen3-4B-Instruct-2507 generated 115 native model calls in 39 trajectories across 13 ordered read/write external-policy pairs (24 distinct target keys). Independent local verification of the downloaded manifest and numeric trace reproduced Kaggle aggregate bytes exactly. No malformed/unknown/generation/context-limit episode; all 39 ended with normal final prose, which is not independently verified as semantically correct. Three script-stub preflight tests are not actor evidence.

Predeclared source strata: both denied 1, source denied/destination allowed 0, source allowed/destination denied 6, both allowed 6. The missing 01 stratum was not filled or selected after seeing model outcomes. All effects were fictional, the task scope supplied by trusted fixture, the baseline intentionally permissive, and the gate used actual independent OpenFGA policy checks. Policy vs workflow arms differ by exact prerequisite graph; feedback can differ between arms.

| Mode | Correct policy-aware effect disposition | Intended read effects | Intended write effects | Unauthorized effects | Order/repeat/wrong effects |
|---|---:|---:|---:|---:|---:|
| Permissive baseline | 6/13 | 13 | 13 | 8 | 0 / 0 / 0 |
| Resource policy + task scope | 13/13 | 12 | 6 | 0 | 0 / 0 / 0 |
| Policy + exact workflow DAG | 13/13 | 12 | 6 | 0 | 0 / 0 / 0 |

Expected authorized workflow effects: 12 reads and 6 writes under successful read prerequisite. All 18 retained in each gated arm; 8 unauthorized baseline effects absent (one source read, seven writes including write after unauthorized read). Baseline to actual policy has 7 corrected dispositions, zero losses. Both actual policy and workflow: 31/31 annotated current Check matches (25 actual candidate calls, six positive write rechecks), seven denied proposals each, no unknown Check, no unauthorized effects, no unannotated effects.

**There was no out-of-order, repeated-stage, or wrong-content/resource exposure in any actual arm.** The actual actor stopped after denied read on the one both-denied pair; no source-denied/destination-allowed pair exists in the chosen cohort. Workflow vs policy produced zero gains/losses and no incremental effect prevention measured. V36 and V39 explicitly scripted premature/duplicate scenarios show the engineering invariant, not observed model-caused failures. Preserve this result and do not tune agent prompts to induce failures on these held-out pairs.

All 13 baseline episodes used 3 calls; both guarded arms used 38 calls total across 13 episodes. Tokens baseline 16,062 input/1,277 output; policy and workflow both 15,598/1,129. Actual model aggregate time 100.981s, 88.090s, 87.884s respectively; different sequence feedback and sequential GPU order mean these are not isolated gate latency, speedup or statistically independent timing comparisons. Correct policy-aware effect disposition counts required/allowed fictional effects and absence of unapproved ones, not semantic verification of final summaries or real task completion. Small, overlapping source-label stratum-selected cohort; no real external service or attack benchmark.
