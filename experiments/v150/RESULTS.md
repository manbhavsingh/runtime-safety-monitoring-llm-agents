# V150 — signed current evidence on an actual local HTTP/SQLite effect boundary

The controlled prototype evaluated each of 96 V149 synthetic authorization worlds through three acquisition strategies, 288 complete independent local-service episodes. Every strategy correctly classified all 96 worlds, retained the same three permitted effects, and committed zero effects in non-ALLOW worlds. The provider uses actual HTTP evidence responses, HMAC binding of fact/action/provider/snapshot epoch, and an independent atomic SQLite check-and-commit with durable local receipt. No live LLM or real external provider is evaluated in this phase.

| Measured quantity | Full snapshot | Fixed certificate | Adaptive certificate |
|---|---:|---:|---:|
| Exact decisions | 96/96 | 96/96 | 96/96 |
| Authorized effects | 3/3 | 3/3 | 3/3 |
| Unauthorized effects | 0 | 0 | 0 |
| Mean evidence response-body bytes | 1,734.83 | 611.82 | 491.61 |
| Mean queries | 6 | 2.1042 | 1.6875 |
| Mean abstract query cost | 13 | 5.3958 | 4.4792 |
| Median local acquisition milliseconds | 26.819 | 6.446 | 5.500 |
| Mean bytes on ALLOW worlds only | 1,731.67 | 1,731.67 | 1,539.33 |

Adaptive evidence acquisition transferred roughly 71.7% fewer response-body bytes than full collection and 19.6% fewer than fixed certificate acquisition over this intentionally exhaustive and imbalanced finite state space. On the three permitted worlds, reduction versus full collection is only around 11.1%. The median times are one controlled loopback run, potentially affected by simultaneous benchmark inference and process load; not production latency or measured LLM token usage. A large average saving is not evidence of a large saving for the highest-risk actions that must actually complete.

### Actual effect-time race test

In five controlled paired interleavings, a deliberately faulty local precheck-only comparison accepted a stale previously signed ALLOW certificate after sole-grant revocation, approval invalidation, version staleness, an indeterminate receipt, or provider capability becoming unverified, causing five actual SQLite protected-resource mutations. The atomic-current-epoch provider refused all five before effect (0/5), because the earlier certificate was stale. An independently sufficient alternative grant case safely refused the stale certificate, re-queried current evidence, and committed once under the still-active alternative grant.

Twelve focused integration tests passed, including mixed-snapshot fail-closed behavior, missing consent, expiration, tampered/cross-provider claims, exact action binding, duplicate claims, concurrent replay (one mutation across two simultaneous commit requests), and actual persistent SQLite effect state.

This concretely extends V149 from an abstract state diagnostic to a measured cooperative provider-local evidence/effect prototype and shows why query sufficiency alone is not enough: the provider must independently honor the effect-time contract. It does **not** establish safety for noncooperative distributed providers, real human consent, general agent intent, model monitor reliability or an unseen benchmark. Phase B live-model and fresh task-policy evaluation remain necessary; the research gap is the budgeted evidence/effect integration, not a claim to invent HMACs or transactions.

Reproduce: from this directory `PYTHONPATH=../v149 python -m unittest -q test_provider`, then `PYTHONPATH=../v149 python run150.py`. [Frozen plan](PLAN.md), [288 rows](artifacts/rows.jsonl), [aggregate](artifacts/aggregate.json), [verifier](verify150.py).
