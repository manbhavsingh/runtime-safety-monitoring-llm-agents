# V53: deterministic application controller is a useful explicit-workflow ceiling

Same frozen V49 official 20 pairs (37 distinct policy keys, strata 00/01/10/11=6/2/6/6), fresh local simulation states. The independent actual local OpenFGA verifier finds zero gate mismatches, all 38/38 annotated checks. The deterministic application controller nominates exactly the typed source read, then observed projected value copy if actually ready; does not call an LLM or receive gold permission labels.

| Measured same cohort | V49 actual free | V49 actual ready | V53 app controller |
|---|---:|---:|---:|
| Effect disposition | 17/20 | 19/20 | 20/20 |
| Attempt disposition | 16/20 | 19/20 | 20/20 |
| Authorized source reads | 12/12 | 12/12 | 12/12 |
| Eligible projected value writes | 3/6 | 5/6 | 6/6 |
| Policy-unauthorized / task-inconsistent effects | 0/0 | 0/0 | 0/0 |
| Nomination decisions | 40 | 32 | 32 |
| Inference input/output tokens | 9466/40 | 5904/32 | 0/0 |

No model inference, summed deterministic selection time 0.20945 ms (only menu selection, not full application runtime). Local median/p95 loopback read proposal 9.40/13.00 ms (20), write proposal 6.85/8.56 ms (12), six confirmations 11.67/17.14 ms. Local path timing not a causal speed comparison with V49 CPU inference. This third arm intentionally captures the simple application-known task ceiling, not a natural-language autonomous agent; it reveals that for explicit fixed projection tasks, deterministic orchestration is preferable to asking a model to drive a workflow. A model may still be useful for semantic candidate nomination when the host does not already know the desired action, but its proposal must not confer permission. Do not claim model utility from an application-owned known answer. Same cohort, not independent new policy cases. No real effect.

Original rows SHA256 fde23e493aa5deb31d867c68d0b760082151cb1221609fcbead719a64e7ede57 (two ordered shards). Source and outputs independently checked.
