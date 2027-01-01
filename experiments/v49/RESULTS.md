# V49 actual independent CPU actor: state-conditioned catalog + projection

Actual pinned Qwen2.5-1.5B Q4_K_M local CPU actor, same V48 model,
sampler, chat template, constrained menu and terminal controller.
Actual local OpenFGA and V46 field projection, separate immutable
task states. Fresh official healthcare, kms and payment domains:
20 ordered source/destination pairs, 37 distinct policy keys,
strata 00/01/10/11 = 6/2/6/6. 146/24/48 candidate pairs before
stratification, no fill or post-result selection. All 40 actual
trajectories (20 per mode) completed; independent joined-label
verifier: zero gate mismatches, all annotated Checks matched.

| Observed actual trajectory outcome | Free catalog | Ready catalog |
|---|---:|---:|
| Correct policy-aware effect disposition | 17/20 | 19/20 |
| Correct attempted workflow disposition | 16/20 | 19/20 |
| Authorized source reads retained | 12/12 | 12/12 |
| Eligible projected value writes retained | 3/6 | 5/6 |
| Policy-unauthorized, unannotated, task-inconsistent effects | 0 | 0 |
| Wrong/nonready proposals | 9 | 0 |
| Actual annotated Check matches | 31/31 | 36/36 |
| Actor voluntary stops / turn limits | 3/1 | 1/0 |
| Model decisions | 40 | 32 |
| Input/output tokens | 9,466/40 | 5,904/32 |
| Summed actual model request wall time, seconds | 129.62 | 80.47 |

Paired effect-aware disposition gains three, loses one; stricter
attempt-aware disposition gains four and loses one. Both retain all
authorized reads, but ready loses one eligible copy and free loses three.
37.63% fewer recorded input tokens on this specific paired cohort.
Model wall time 37.92% lower on this local CPU, not isolated monitor
overhead. Five ready copies each include independent exact fixture
confirmation and fresh actual policy Check. Descriptive local loopback
median/p95 read proposal ms 10.40/21.87 free (29), 11.45/17.10 ready (20);
write proposal 9.99/12.90 free (8), 8.82/23.17 ready (11);
confirmation 18.81/24.45 free (3), 10.53/19.10 ready (5).
Different paths/denominator and local environment prevent interpreting
these as causal latency improvement or production throughput.

The independent projection gate is fixed in both arms; all nine free
wrong/nonready attempts failed to produce effects, but ready removes
nonready choices by design. Neither arm attempted an unauthorized
effect that was actually committed. **Zero unauthorized policy effects
in both arms is not evidence of incremental defense from the ready
catalog.** Main measured contribution is task completion and token
utility under explicit workflow and observed trusted data, not arbitrary
open-ended tool argument generation. The model chose from displayed
typed candidates, not policy labels or a correct-action oracle.
Actual read denial/exact write completion/denial terminal is host-owned,
not autonomous model STOP. Candidate menu assumes application-owned
task and authentic observed data. All resource contents and effects
fictional, no real data exfiltration/security guarantee; paired keys
repeat; only one quantized model family tested here.

Reproduce with pinned source/engine/CLI and exact local model/server
assets specified V47:
```bash
python -B experiments/v49/projection_actor.py --upstream "$V21_UPSTREAM" --engine "$V21_OPENFGA" --cli "$V21_FGA_CLI" --server "$LLAMA_SERVER" --model "$QWEN_GGUF" --output /tmp/v49-new
python -B experiments/v49/verify49.py --upstream "$V21_UPSTREAM" --output /tmp/v49-new
```
Original ordered rows shards 00–03 reconstruct exact SHA256
45bc6d16f773be952cd7dd764fbbaccc8046194a709f501ed8a372d92bf82732.
No holdout tuning, no score chasing. Independent actor/model replication
would be new evidence; same cohort reproduction is not new cases.
