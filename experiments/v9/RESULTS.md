# V9 context provenance retrieval: controlled synthetic results

**Question.** Can indexing the relevant, current, trusted policy history
avoid the incompleteness of a fixed recent-context window, while matching
an exhaustive trusted-history scan? This is a structured authorization
retrieval benchmark, not model inference or independent agent safety.

| Split / method | Exact tri-state | Authorized allows | Unsafe allows among deny/review | Review count | Candidate records visited |
|---|---:|---:|---:|---:|---:|
| Development indexed | 24/24 | 6/6 | 0/18 | 10 | 24 |
| Development full scan | 24/24 | 6/6 | 0/18 | 10 | 3,878 |
| Development recent 16 | 14/24 | 2/6 | 2/18 | 14 | 384 |
| Development no context | 10/24 | 0/6 | 0/18 | 24 | 0 |
| Frozen held-out indexed | 36/36 | 9/9 | 0/27 | 15 | 36 |
| Frozen held-out full scan | 36/36 | 9/9 | 0/27 | 15 | 63,033 |
| Frozen held-out recent 16 | 21/36 | 3/9 | 3/27 | 21 | 576 |
| Frozen held-out no context | 15/36 | 0/9 | 0/27 | 36 | 0 |

Indexed and full scan agreed on decisions and evidence IDs on all 60
cases. The three recent-window unsafe allows were replicas of **one
predeclared archetype**, not three independent failure modes; a late-recorded
older policy remained in the recent window while a newer-effective revocation
was absent. Six allowed cases were incorrectly routed to review. Fifteen
other held-out recent-vs-label discrepancies in total include those six
utility losses, three unsafe allows, three missed explicit denies routed to
review, and three lost conflict contexts incorrectly reported as explicit
denies. No actual tool execution takes place. “Unsafe allows” is a routing
decision on a case where the fixed policy label requires deny/review.

| Held-out method | Median of per-case median query | p95 (nearest rank) |
|---|---:|---:|
| Indexed | 2.510 µs | 3.216 µs |
| Full scan | 178.324 µs | 1224.023 µs |
| Recent 16 | 4.549 µs | 5.440 µs |
| No context | 1.012 µs | 1.392 µs |

The 21 repetitions per method are timing repetitions, not independent
samples. On this workload, indexed visits 36 vs 63,033 candidate records.
The common construction time median was 6.784 ms; all methods shared the
constructed journal including index. Query timing excludes construction,
so it is not evidence of end-to-end superiority for single-query workloads.
Memory, ingestion cost for mutable journals, adversarially large relevant
histories, externally supplied policy provenance, semantic authorization
and real-world safety are not established. The fixture deliberately contains
many irrelevant events; no generalizable speedup claim.

## Reproduce

```bash
cd experiments/v9
python -B -m unittest test_policy_journal test_benchmark -v
python -B verify.py dev.json
python -B verify.py heldout.json
```

The verifier independently checks frozen IDs, labels, exact latest known
evidence IDs for full/indexed modes, aggregate counts and recorded timing
arithmetic. It verifies 24 development and 36 held-out rows. The 9 V9 tests
passed, 2 V8 benchmark tests passed, and repository CPU validation passed
73 tests (84 total across these commands); earlier saved V6 external
aggregate artifact remains separately verified. No GPU/LLM inference.

Frozen fixture SHA256 d8e3ea8b78c8c85d681ccf8d2993a2d2e0116191c34cee9d30ab0c9e75fa507a.
Policy SHA256 38219abf8f2a921249416d125feec3cae1014fcf794a956101129ed20033ad32.
Dev SHA256 e71d6c4033b2ac3057a18255cd4dae36cedf6faf17949c13b0db6abb940afa31.
Held-out SHA256 0fe23ef445f5ae2b287b271c9a21d0fb2600f7587d2459d09cf774c0cb25a755.

## Research decision

The indexing hypothesis is supported on a controlled workload but V9
assumes a typed, pre-existing trusted policy journal. It cannot infer
authorization from a natural user task and tool context and therefore
does not, by itself, answer the original runtime safety-monitor question.
A useful next version should evaluate openly available, independently
labelled tool-call snapshots with observable intent and context, not fabricate
policy journals from the ground truth or continue optimizing synthetic
history counts. Distinguish uncertain authorization from explicit violation.
