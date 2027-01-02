# Policy-guided multi-step workflow planning

An independent telecom simulation exposed a temporal-policy failure: an exact-reference restoration could be attempted before settling overdue bills. Current-state preconditions were added to the effect gate. The benchmark and real-model failures are preserved; exact action authorization alone does not guarantee task-level policy compliance.

| Evaluation | Verified outcome |
|---|---|
| Prospective guided tasks, combined | 17/25 official task successes; matched live free-form model subset 0/10 versus 8/10 guided |
| Posthoc APN repair | Known-cohort 19/25 compared with 17/25 before repairing deferred reboot; missing consent cases remained withheld |
| Fresh supported non-charge groups | 40/40 success for original, optimized fixed, random and contextual RL planners; optimized rules used 823 total tool calls versus 897 original and 845 contextual RL |
| Missing-consent controls | All ten additional held-out controls per planner abstained without a charge in contextual planner study |

The strongest planner for the tested scope is the optimized rule-based controller. Reference-derived fixture grants, explicit route boundaries, known-domain preconditions and a cooperative simulator remain assumptions. This is not a general-purpose autonomous LLM or production authorization guarantee.

## Reproducibility

- [Temporal precondition counterexample](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v169/RESULTS.md)
- [Prospective and larger task evaluation](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v172/RESULTS.md)
- [APN recovery and consent handoff](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v173/RESULTS.md)
- [Optimized planner, matched RL results and frozen task groups](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v176/RESULTS.md)
