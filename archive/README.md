# Archived research history

The default branch is a curated, runnable presentation of the research. **Nothing was erased from Git history.** All numbered experiment folders, frozen protocols, datasets/pins, logs, raw numeric artifacts, failed runs, historical implementations, and reproducibility scripts remain available in the full research branch. The original merged default-branch snapshot is also preserved by its immutable commit.

- [Complete chronological experiment archive](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/research/v8-runtime-prototype/experiments)
- [Exact pre-cleanup merged main snapshot](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/ac22afc3ab9dcff3f9d78b42eb075a430bfa1575) (also retained as a backup ref)
- [Original V3 preprint and code](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/fa76e8de2f4e99e0129ce1a6f22b95618d4aff1b)
- [Full archival reproduction guide, study history and limitations](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/README.md)

## Selected milestones

| Work | Evidence |
|---|---|
| Initial risk classifier and matched tool-call benchmark | [V3](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/V3_RESULTS.md), [external replay failure V4](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/research/v4-external-agent-replay) |
| Runtime authorization, durable effects, scoped provider integration | [V100 coordinated revocation](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v100/RESULTS.md), [V122 CPU reproduction](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v122/RESULTS.md) |
| Native model tool calling and multi-tool evaluations | [V127](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v127/RESULTS.md), [V136](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v136/RESULTS.md), [V141 prospective](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v141/RESULTS.md) |
| Independent live holdout | [V148 verified negative holdout result](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v148/RESULTS.md) |
| Fresh evidence sufficiency, adaptive acquisition and provider checks | [V149](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v149/RESULTS.md), [V150](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v150/RESULTS.md) |
| Independently authored OPA policy transfer and matched authorization cases | [V151](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v151/RESULTS.md), [V152](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v152/RESULTS.md), [V153](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v153/RESULTS.md) |
| Missing-evidence cost and conservative current implementation | [V154](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v154/RESULTS.md), [V155](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v155/RESULTS.md) |

| Goal-scoped legitimate alternatives and bundled provider effects | [V156 repair](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v156/RESULTS.md), [V157 prospective task-transfer](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/research/v8-runtime-prototype/experiments/v157/RESULTS.md) |

Reproduce historical experiments from the archive branch and its original instructions, not by mixing archived scripts with the curated main package. Multiple iterations are not independent samples, and version numbers are not a publication count. Negative findings and interrupted tests are preserved deliberately.
