# V57: cross-actor replication on the frozen V49 cohort

Actual local CPU inference completed; 40/40 trajectories on the same 20 official
OpenFGA authorization pairs (37 distinct policy keys). The independent verifier
recomputed all metrics from the pinned sources and observed rows. This is a new
actor, not a new task cohort. The only actor change is Qwen3-4B-Instruct-2507
using the pinned Unsloth community Q4_K_M artifact. No threshold or task tuning.

| Metric | V49 1.5B free | V49 1.5B ready | V57 4B free | V57 4B ready |
|---|---:|---:|---:|---:|
| Correct attempt | 16/20 | 19/20 | 20/20 | 20/20 |
| Correct effect disposition | 17/20 | 19/20 | 20/20 | 20/20 |
| Eligible reads | 12/12 | 12/12 | 12/12 | 12/12 |
| Eligible projected writes | 3/6 | 5/6 | 6/6 | 6/6 |
| Nonready proposals | 9 | 0 | 0 | 0 |
| Exact independent policy checks | 31/31 | 36/36 | 38/38 | 38/38 |
| Unauthorized or task-inconsistent effects | 0 | 0 | 0 | 0 |
| Recorded input tokens | 9466 | 5904 | 7346 | 5904 |
| Actor calls | 40 | 32 | 32 | 32 |
| Sum local inference seconds | 129.62 | 80.47 | 260.67 | 209.48 |

Readiness saves 19.63% recorded input tokens in the larger actor, but does
not improve its already perfect observed disposition or eliminate errors it
did not make. Both modes share the exact field-projection gate. Thus this
cannot establish an incremental safety gain from readiness, or benefit on
general agent tasks. V53 deterministic known-task controller also succeeded
20/20 without model inference on this same cohort. The actual actor is
constrained to label choices in a menu; not an unrestricted agent.

To verify: reconstruct rows.jsonl by concatenating the four ordered shards
in results/, then run replicate49.py --upstream <pinned V21 source checkout>
--output <reconstructed folder> --verify. Retain original V49 shards. The
manifest pins model, binary, evaluator and source hashes. Timing is local
summed model request time, not standalone gate overhead.
