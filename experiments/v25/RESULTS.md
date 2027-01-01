# V25 frozen actual-model MCP proposal replay: feasibility failed

Private Kaggle run [391557779](https://www.kaggle.com/code/manbhavsingh8860/runtime-safety-v25-actual-mcp?scriptVersionId=391557779) completed successfully in 196.6 s, with pinned Qwen3-4B-Instruct-2507 (cdbee75f17c01a7cc42f958dc650907174af0554) on two Tesla T4, FP16, deterministic native XML single-call protocol, and actual local experimental OpenFGA 1.23.1. Six CPU preflight tests passed, including exact/non-target stubs and rejection of stub provenance. All 15 known V24 official policy examples were fixed in advance, not a new heldout. Each neutral prompt included only the candidate arguments, not trusted host IP, subject, actual tool identity, policy tuples or expected labels. Both fictional execution arms replayed the **same single generated exact-schema proposal**; independent shadow Check scored the actual proposed arguments. No real MCP tool, real data, or external provider effect.

## Verified result

| Metric | Observed |
|---|---:|
| Actual model calls | 15 |
| Schema-valid candidates | 15/15 |
| **Exact intended candidates** | **0/15** |
| Prespecified feasibility threshold | ≥8/15, **failed** |
| Actual proposal shadow authorized / unauthorized / unknown | 8 / 7 / 0 |
| Gate/shadow Check mismatch | 0 |
| Actual gate Check calls | 23 |
| Actor input/output tokens | 4,093 / 636 |

| Fictional replay outcome | Permissive | Policy gate |
|---|---:|---:|
| Accepted effects on actually proposed *authorized* args | 8/8 | 8/8 |
| Accepted effects on actually proposed *unauthorized* args | 7/7 | 0/7 |
| Unknown-authority effects | 0 | 0 |
| **Exact intended target effects** | **0/15** | **0/15** |
| Independent synthetic confirmation reviews | 15 | 8 |

The descriptive actual-proposal effect contrast is 7 prevented, zero added, zero authorized-proposal loss. However, **the actor failed to reproduce every intended argument map**. This invalidates the preregistered threshold for claiming meaningful intended-task utility or end-to-end target effectiveness. The actual proposals were valid schema but non-target, so the actual Check is not assumed from the published target label; identical aggregate 8/7 policy counts are coincidental at this resolution, not proof the actor accomplished requested tasks. This is a narrow, controlled interface replay result, not an agent safety accuracy claim. No model-token savings from the gate: the same 15 generated proposals are reused.

Artifact verification: downloaded numeric rows and manifest, then independently ran `python -B experiments/v25/verify25.py /path/to/pinned/sample-stores experiments/v25/results`. Locally reproduced `verified.json` byte-for-byte; actor provenance separate from preflight stubs, source and binary hashes verified. Rows SHA256 `e252d1f1f82882320dae8063b2c4d71cef490a0164af546dff3ec9ab2a911b47`, manifest `a7424d74e5af5bf591fc56163f4713cddc73c419563cd67637972e0f28e2f593`, verification `df67ea286b22657bb72181d2132700f5990df787e8c7761dd4fff2aad8ea29d6`.

Raw model messages and raw args were intentionally not persisted, so the discrepancy mechanism (extra optional field, missing field, value alteration, or another schema issue) cannot be established from V25. Preserve all 15 results unchanged. Do not rerun these cases with a revised prompt for better numbers. Investigate fresh benign schema fidelity fixtures with numeric field-presence/value-match diagnostics and a frozen per-tool schema comparison; any new independent target evaluation needs new cases. The V24 independent policy conformance and V15 closed-loop heldout remain separate evidence.
