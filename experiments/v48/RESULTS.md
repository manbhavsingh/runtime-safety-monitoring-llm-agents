# V48: actual CPU actor with host-owned stage readiness

Pinned Qwen2.5-1.5B Q4_K_M CPU actor as V47, same sampler and grammar
mechanism. New eight benign tasks × two modes; all 16 bounded trajectories
complete execution. The application, not the model, ends on intended
source denial or successful exact observed-value copy in both modes.

| Actual scripted actor measure | Free catalog | Ready catalog |
|---|---:|---:|
| Exact allowed copy workflows | 3/4 | 3/4 |
| Exact blocked-read disposition | 4/4 | 4/4 |
| Nonready/incorrect proposals | 3 | 0 |
| No-choice or turn-limit episodes | 1 | 0 |
| Early actor STOP | 0 | 1 |
| Decisions | 14 | 12 |
| Input/output tokens | 2,314/14 | 1,632/12 |
| Summed local model request wall ms | 32,881.14 | 23,410.61 |

Ready mode passes frozen feasibility (3/4, 4/4, zero limits), removing
nonready attempts by catalog construction. It **does not improve aggregate
exact utility** versus free (both 3/4 allowed): ready-01 free repeats to
limit while ready succeeds; ready-07 free succeeds while ready chooses
early STOP. Both have correct four denied-source dispositions due the
shared host terminal condition. Ready uses 29.5% fewer recorded input
tokens on these small paired tasks, not universal overhead/latency claim.
Stage pruning is application-owned, no policy labels or correct-choice
oracle; after read the model still chooses among observed-value write,
stale-value write and STOP. All actual model outputs are bounded labels.
No actual policy engine/effects in this development study, no external
safety efficacy claim. Actual independent policy+projection test V49 is
justified by the predeclared gate; new official domains only, no tuning
on V48. Preserve all results.
