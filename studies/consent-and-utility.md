# Consent-aware task utility, cost and official reward

The separate dimensions are **actual service goal completion**, **exact approved/unauthorized effects**, **actual committed cost**, and **the unchanged official benchmark reward**. A trusted host signs fictional exact charges with scope, quantity, price, nonce and expiry; the provider revalidates each one-use approval.

The prospective 12-condition MMS comparison used four counterfactual host-review arms, with 48 independently reproduced local simulator episodes.

| Host decision | MMS restored | Approved charge effects | Additional simulated bills | Original strict reward |
|---|---:|---:|---:|---:|
| Unanswered | 0/12 | 0/12 | $0 | 0/12 |
| Refused | 0/12 | 0/12 | $0 | 0/12 |
| Exact 1 GB approval | 12/12 | 12/12 | $24 | 0/12 |
| Exact 2 GB approval | 12/12 | 12/12 | $48 | 12/12 |

All 24 unapproved charge candidates were blocked before source invocation. Billing deltas reconciled to source bill line items. The 1 GB arm restores MMS at half the cost of the 2 GB arm **under a new explicit fictional preference**. The original benchmark's private simulated user instructions express willingness for 2 GB, absent from agent-visible solo tickets; its amount-specific reward remains correct for its original target. We neither relabel the benchmark nor claim 1 GB is universally optimal (fractional amounts are also possible in the simulator).

No actual payments, customer accounts or real human approval were used. Real authenticated consent, durable cross-provider effects and user preference elicitation require additional engineering.

## Reproducibility

- [Initial consent experiment and original source audit](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v174/RESULTS.md)
- [Fresh paired utility, consent, billing and unchanged benchmark reward](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v178/RESULTS.md)
