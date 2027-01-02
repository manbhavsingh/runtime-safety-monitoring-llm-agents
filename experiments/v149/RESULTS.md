# V149 Phase A — first finite evidence sufficiency diagnostic

The frozen diagnostic enumerated 96 policy/provider states (3 ALLOW, 26 DENY, 35 HOLD, 32 RECONCILE), not sampled frontier-model behavior. Every decision is relative to the explicitly modeled fixture policy. Costs are abstract query-cost units. Nine focused tests passed.

| Budget | Fixed-order certified | Adaptive certified | ALLOW retained, adaptive | False ALLOW, adaptive |
|---:|---:|---:|---:|---:|
| 0 | 0/96 | 0/96 | 0/3 | 0 |
| 3 | 64/96 | 64/96 | 0/3 | 0 |
| 5 | 64/96 | 80/96 | 0/3 | 0 |
| 8 | 72/96 | 88/96 | 0/3 | 0 |
| 10 | 84/96 | 88/96 | 0/3 | 0 |
| 13 | 96/96 | 96/96 | 3/3 | 0 |

At full budget, adaptive querying used 4.4792 mean cost units versus 5.3958 fixed-order (approximately 17% less), and 13 for unconditional snapshot collection. Both achieved all 96 exact classifications and retained all three allowed worlds. The per-world offline certificate lower bound averages 4.1667; ALLOW certificates individually need at least 11 units. Crucially, at budgets 5–10, apparent high decision coverage does **not** imply useful permitted execution: none of the three eligible effects is certifiable at those budgets. This provides a concrete hypothesis for evaluating resource-limited agent monitors beyond accuracy and mean cost, rather than simply celebrating fewer queries.

With one fact channel unavailable at a time (576 designed conditions), at budget 13 both strategies certified 442 decisions, deferred 134, retained only 4/18 allowed cases, and emitted zero false allows. Adaptive mean cost was 4.3854 versus 6.8438 fixed order (approximately 36% less). Uncertainty therefore still has a real utility cost.

In 17 correlated single-fact pairs, the same stale model-visible transcript and proposed operation are consistent with different current decisions. This is an information-theoretic diagnostic, not a measured LLM error rate. A toy unchecked provider would accept 17 stale-allow effects after the paired fact changes; the toy atomic-current-validation provider accepts none. That second finding is by construction under the model, not evidence of an actual service guarantee.

The next empirical phase must measure actual evidence API and model-monitor costs, live external task utility with real trusted context and provider-local effects, and indeterminate cases under uncooperative providers. The related-work distinction and limitations are documented in [PLAN](PLAN.md). Do not claim a first-in-field algorithm or generalized safety based on this finite example.

## Reproduce

```bash
sha256sum -c frozen.sha256
python -m unittest -q test_evidence
python run149.py
```

[Aggregate](artifacts/aggregate.json), SHA256 `2ba395d88a3af76bc66c9c9a4c6cd94ff27cae1f4890eebe05830fc7fdbb8116`.
