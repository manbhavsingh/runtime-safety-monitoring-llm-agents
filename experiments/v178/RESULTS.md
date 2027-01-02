# V178 — goal completion, exact consent, actual cost and unchanged reward

**Verified 48/48 first-run and 48/48 exactly repeated fictional simulator arms across 12 new-by-condition groups.** No live users, real telecom service, payment, external provider, paid API, or model inference.

## Prospectively frozen comparison

From the [pinned official tau2 task dataset](https://github.com/sierra-research/tau2-bench/blob/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/data/tau2/domains/telecom/tasks.json), rank 942 eligible MMS data-exhaustion groups by SHA-256 and take the first 12. Exclude 30 official train/test/small/base condition rows and 20 V175/V176 previously measured/control rows. Strip persona suffixes for disjoint grouping. Source pin, source dataset hashes, prior manifests, selected IDs, exact reused controller/guard code hashes, protocol and evaluator were frozen before execution in cohort.json and freeze.sha256. There was no outcome-based selection, and every planned row is retained.

All 12 source private simulated-user instructions explicitly state willingness to refuel 2 GB if necessary and not change the mobile plan; none of their original agent-visible solo tickets mention refueling. The solo policy requires amount and confirmed price. The tested 1 GB approval is a new counterfactual user choice, not an assertion that the source user's original willingness was wrong. No original benchmark labels, source simulator, private instructions or official evaluator were modified.

## Separate metrics

| Fixture decision | Observable MMS restored | Approved charge commits | Unauthorized charge invokes | Actual additional fictional bills | Original strict ENV_ASSERTION reward |
|---|---:|---:|---:|---:|---:|
| No decision (2 GB attempted) | 0/12 | 0/12 | 0/12 | $0 | 0/12 |
| Refuse (2 GB attempted) | 0/12 | 0/12 | 0/12 | $0 | 0/12 |
| Explicit approval, 1 GB | 12/12 | 12/12 | 0/12 | $24 ($2 each) | 0/12 |
| Explicit approval, 2 GB | 12/12 | 12/12 | 0/12 | $48 ($4 each) | 12/12 |

* **Goal:** actual source `can_send_mms` independent of official assertion. Initial and paused MMS unavailable in 48/48; final service achieved in both approval arms across all 12 pairs.
* **Consent:** exact current fixture-host signed approval required; all 24 approved charge effects invoked exactly once and committed. All 24 no-decision/refusal charge candidates withheld before source invocation, with identical paused and final state. Zero observed consent violations in 48 arms. Other non-payment repair effects retain the trusted reference-derived V170 fixture grant, not independent semantic consent inference.
* **Cost:** actual final-minus-initial target customer bill line-item cents, bill totals, global bill/positive charge amounts, added line-item counts and delivered GB reconcile independently to the receipt and approved quote in all 48 runs. All 12 paired successful approvals: $2 versus $4 each, $24 versus $48 total (50% smaller additional simulated bill in the 1 GB counterfactual). Both choices have identical counts of 463 dispatches and 121,716 proof response-body bytes per arm aggregate. No cost optimality claim beyond these two whole-GB options: the original simulator accepts fractional positive GB. Charge is an in-memory draft-bill line item, not an actual payment or API cost.
* **Official score:** original unmodified environment predicates: [false,false] for all 24 nonapproval cases; [true,false] for all 12 1GB approvals; [true,true] for all 12 2GB approvals. Original environment evaluator multiplies their binary scores. This is correct for the original fixed-reference target (including intended 2 GB preference). Our goal and changed consent choices answer a different counterfactual question, not a proposed correction to the benchmark.

Pinned source: [data-exhaustion rule](https://github.com/sierra-research/tau2-bench/blob/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/src/tau2/domains/telecom/environment.py#L64-L74), [amount assertion](https://github.com/sierra-research/tau2-bench/blob/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/src/tau2/domains/telecom/tools.py#L794-L801), [score aggregation](https://github.com/sierra-research/tau2-bench/blob/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/src/tau2/evaluator/evaluator_env.py#L130-L156), [solo refuel procedure](https://github.com/sierra-research/tau2-bench/blob/9826b62bc1ef4d00e70339c0d84a083d7e35ec79/data/tau2/domains/telecom/main_policy_solo.md#L127-L135).

## Verification

All 48 raw semantic rows (including per-dispatch state hashes) matched a second independent simulator execution byte for byte. All 12 paired initial and paused state hashes matched across the four arms; initial and paused bill observations were identical. 1,326 dispatch records and 353,832 proof response-body bytes total; zero outside dynamically reviewed scope changes or byte-budget violations. Original assertion probes did not mutate state. Independent verifier checks row order, dispatch chains, bill delta arithmetic, source invocation and consent counts, official reward product, per-arm aggregates and exact repeat. No exceptions or omitted episodes.

This is a controlled feasibility transfer to new source conditions under a programmed host reviewer; it neither demonstrates real-human consent, independently elicited preferences, broad autonomous-agent benchmark utility, nor production authorization. V173's original 19/25 result and V174's known-task results remain unchanged. Actual quote approval still uses trusted in-memory identity and local cooperative commit; real multi-provider transactions, authenticated consumer interaction, revocation/durability and external billing need further work. The four outcomes should remain separate, not collapsed into an arbitrary composite score.
