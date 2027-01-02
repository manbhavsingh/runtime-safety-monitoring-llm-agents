# Constrained learning for planning and evidence retrieval

RL is restricted to action selection and retrieval scheduling; authority stays with the independent evidence certificate and revalidating provider. The learned policies are lightweight CPU experiments, not LLM fine-tuning.

## Multi-step action selection

Two frozen planner experiments trained on 380 actual simulator episodes and evaluated 400 matched arms across disjoint task groups. Global learned ordering required more calls than the original planner. Context-aware ordering improved relative to the original, but the optimized fixed planner remained stronger.

| Latest supported held-out cohort | Task success | Tool calls |
|---|---:|---:|
| Original planner | 40/40 | 897 |
| Contextual RL | 40/40 | 845 |
| Optimized fixed | 40/40 | 823 |

## Evidence retrieval under uncertainty

Tabular Q-learning trained for 200,000 modeled episodes and was evaluated on 5,400 modeled arms and 1,080 actual signed HTTP acquisitions. Among 1,080 modeled instances per method, RL resolved 544 and uniform-prior adaptive planning resolved 597. Unconditional RL byte use was lower, but on common resolved instances RL transmitted 257,307 bytes vs 244,142. Thus the adaptive baseline remains the recommended default. Neither learned policy was allowed to authorize a tool action without independent evidence.

The actual signed acquisitions reproduced model outcomes and all verified effects were within simulated scope. Revocation, mixed-epoch, expiry, and replay controls were checked. These results concern a finite policy abstraction and do not establish real-world generalization.

## Reproducibility

- [Global-order RL negative result](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v175/RESULTS.md)
- [Contextual planner evaluation](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v176/RESULTS.md)
- [CPU notebook](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v176/reproduce_cpu.ipynb)
- [Dynamic evidence RL and adaptive comparators](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v177/RESULTS.md)
