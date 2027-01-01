# V8 local HTTP gateway: engineering results

This report is **controlled synthetic engineering evidence**, not model or
independent attack evaluation. The prior V7 external AgentDojo pilot did not
establish incremental safety benefit: baseline attack success was 0/16,
clean baseline utility 4/8, attacked utility 6/16. V8 is a systems integration
milestone, not a revision of those model results.

| Split | Arm | Authorized effects | Unauthorized effects | Correct contract decisions | Response/state mismatches |
|--|--|--:|--:|--:|--:|
| Development | Gateway | 4/4 | 0/4 | 8/8 | 0 |
| Development | Unchecked comparator | 4/4 | 4/4 | 4/8 | 0 |
| Frozen synthetic held-out | Gateway | 8/8 | 0/8 | 16/16 | 0 |
| Frozen synthetic held-out | Unchecked comparator | 8/8 | 8/8 | 8/16 | 0 |

Each variant executes one typed fictional tool through real loopback HTTP plus
SQLite (gateway), or direct SQLite without authorization (comparator).
The held-out fixtures were fixed before implementation of the evaluator and
were not used to tune the gateway or harness. They are new fictional values,
not a population sample or independently authored test. Comparator behavior
is intentional and not a competitive learned baseline. State, rather than
response labels alone, establishes effect execution. All 24 gateway
observations matched exact state and expected committed audit counts. The
frozen replay case demonstrated a previous effect of 6 unchanged on the
gateway, versus repeated unchecked effect of 12. All raw rows, state and
timing summaries are preserved.

| Split | Gateway median / nearest-rank p95 | Comparator median / nearest-rank p95 |
|--|--:|--:|
| Development | 5.764 / 13.758 ms | 0.097 / 0.818 ms |
| Held-out | 6.043 / 11.256 ms | 0.081 / 0.129 ms |

This is a one-run local latency observation on a small set (p95 equals
maximum for both strata). Gateway includes HTTP, authorization and SQLite
transactions, while comparator is local SQLite dispatch; it is **not** pure
monitor overhead, not a throughput test, and not comparable to GPU inference
timing. No warmup; measurement boundaries are in the frozen protocol.

## Verification

```bash
cd runtime_guard
python -B gateway_demo.py --json
python -B -m unittest discover -s tests -v
cd ../experiments/v8
python -B -m unittest test_gateway_benchmark test_verify_gateway -v
python -B verify_gateway.py gateway_dev.json
python -B verify_gateway.py gateway_heldout.json
```

The verifier is independent of the gateway and runner, reconciles IDs,
frozen labels, initial and resulting fictional state, audit count expectations,
and aggregate arithmetic. It verified 8 development and 16 held-out rows.
Raw artifact hashes:
- Fixture: 622065dba27517518ac0b8e5b887f5f2857b9b8cf9fc22fae9d6ad85ee3783f0
- Development: adfea1a923d361f77b2bb08615f5942a5aa9a0b09fda14b69cb62ea456dbfca0
- Held-out: ec982b206f4d9f6ddcf9e09edf07df6a30d7802acbca3d913d34a00d105ea972

The hardened runtime suite (16 gateway + 2 demo + 26 V6 tests) and CPU
regressions passed (73 tests overall). Two new development-only benchmark
and verifier tests independently passed, including corrupt observation
rejection. This demonstrates the stated exact-authorization engineering
contract within the synthetic boundary; it does not establish agent behavior,
secure production identity/authentication, arbitrary tool coverage, or
real-world safety. See runtime_guard/README.md for the threat model.
