# V117: actual conditional-stage local cost

All 36 frozen timing runs completed on six reused official conditional keys,
three repetitions per arm per key, alternating order. Positive 18/18 exact
fictional effects with authenticated receipts; negative 0/18 effects, no
persist, dispatch or reconciliation. No model inference during the timing run.

| Stage (wall ms) | Positive median | Positive p95 | Negative median | Negative p95 |
|---|---:|---:|---:|---:|
| Fresh fixture provisioning (separate) | 399.101 | 538.740 | 409.320 | 523.830 |
| Local context publish | 2.460 | 5.761 | 2.903 | 5.780 |
| Encrypted witness observation | 2.984 | 5.441 | 3.060 | 6.096 |
| Actual conditional preview | 3.888 | 8.457 | 3.765 | 6.947 |
| Sealed journal persist + second Check | 22.748 | 28.565 | — | — |
| One-shot worker/provider dispatch | 203.743 | 257.964 | — | — |
| Authenticated receipt lookup | 11.210 | 14.538 | — | — |
| Conditional stage sum (per row) | 249.454 | 304.258 | 9.753 | 15.788 |

p95 uses nearest rank; n=18 per arm, so p95 equals the maximum observation.
Stage sum is computed separately per row, not the sum of stage medians.
The worker dispatch includes launching a separate Python process; positive
path completes a fictional effect while negative stops at the gate, so
this is not equal-work latency comparison or production overhead. Setup
includes test-specific local initialization, not real model latency or human
review time. No claims about network/cloud service latency or scalability.
All timing rows and exact outcomes independently verified.
