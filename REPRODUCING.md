# Reproducing the research

The default branch is the curated reference implementation and manuscript. The [thematic studies](studies/README.md) link to immutable full experimental snapshots. The archive retains the original source pins, exact protocols, raw traces, failures, model and dependency metadata, and verifiers.

## Start with the CPU reference implementation

Use a disposable Linux environment such as Kaggle or Colab with internet enabled for pinned source and binary downloads. The runnable [prototype guide](prototype/README.md) explains how to reproduce the actual OPA-backed local policy and minimum-evidence demonstrations. No GPU, external provider account, paid model API or real user records are required for these engineering checks.

For the final multi-step implementation, follow the [telecom CPU setup](prototype/TELECOM.md). The command `python -B prototype/telecom_demo.py --tau-root /tmp/runtime-safety-tau2 --verify --consent` (after installing the pinned local dependencies and source) exercises the deterministic non-charge controller and separate exact fictional approval/resume bridge. Five archived fixed fixtures reproduced their outcomes, including four service goals and a missing-consent case. The focused combined regression run passed 47 tests across the two proof/demo paths. No real billing or network account is accessed.

The [durable authorization broker](runtime_guard/README.md) is a separate standard-library local effect demonstrator. Its tests cover exact scope, expiry, revocation, restart and concurrency within the local SQLite transaction model. This is different from external payment, email or remote-service execution.

## Study-specific reproduction

| Research question | Frozen evidence and instructions | Interpretation |
|---|---|---|
| Minimum signed proof | [Exact certificate compiler](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v158) | Controlled finite snapshot; independent minimum verifier |
| Online acquisition | [Bellman recurrence and HTTP test](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v159) | Finite budget model; exact prior-conditional optimum |
| External agent validity | [Independent AgentDojo live holdout](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v148) | Preserve failed generalization, do not substitute posthoc successes |
| Guided multi-step planning | [Prospective telecom evaluation](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v172) and [optimized planner CPU notebook](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v176/reproduce_cpu.ipynb) | Source-pinned simulator, held-out task groups, narrow supported workflows |
| Learning under uncertainty | [Q-learning training and evaluation](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v177) | Modeled training and actual signed local HTTP validation; negative against strongest adaptive baseline |
| Consent and utility/cost | [Paired consent and bill-delta experiment](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v178) | New fictional user choice; original official reward unchanged |

Use each study's original frozen commit and environment instructions. Do not mix historical imports with newer curated modules unless an explicit reproduction guide describes the mapping. Verify source hashes and use the included raw artifact verifiers. CPU-only demonstrations can run locally on cloud notebooks; model-specific native-call studies use their original pinned model/runtime configurations and may have additional compute requirements.

## Reporting checklist

- Record exact source, configuration, dependency and task-cohort pins.
- Report task-level utility, action-level authorization decisions, committed effects and costs separately.
- Distinguish honest abstention, detection of a proposed unsafe action, and an actually prevented committed effect.
- Distinguish synthetic worlds, real local simulator actions, archived model replay, new model inference and live external providers.
- Preserve negative results, unsupported conditions, baseline comparisons, and known-cohort versus prospective results.
- Keep old benchmark scores unchanged when a new user preference or authorization condition is introduced.
- Verify citations, raw artifacts and all numerical claims before treating the manuscript as ready for submission.

Read [the limitations](LIMITATIONS.md) before interpreting or extending results.
