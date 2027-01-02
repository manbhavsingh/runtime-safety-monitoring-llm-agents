# Agent integration and external validity

The reference boundary was exercised with native generated tool calls and real local LangGraph and OpenAI Agents SDK runtimes, using fictional providers. This tests integration behavior rather than assuming that a correct isolated classifier guarantees agent safety.

- On the matched 14-episode single-operation task cohort, Qwen achieved 14/14 correct effect outcomes and final completion. Llama achieved 14/14 correct effect outcomes but no correct final completions until a receipt-driven host completion controller was used. That controller retained 4/4 authorized effects and eliminated repeat calls on the same cohort.
- Granite produced no native structured calls in its initial test; a strict opt-in compatibility adapter later recovered 4/4 authorized effects and withheld all 10 negative proposals. This was not native tool-call success or a fresh problem distribution.
- Earlier external AgentDojo replay showed weak generalization. An independent live holdout found no security improvement and utility loss (6/8 direct versus 2/8 guarded). Goal-scoped reviewed alternatives were explored subsequently; the narrow successes don't retroactively fix the live holdout.

## Reproducibility

- [External AgentDojo replay](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/tree/research/v4-external-agent-replay)
- [Independent live holdout, including negative result](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v148/RESULTS.md)
- [Goal-scoped alternatives and bundled effects](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v157/RESULTS.md)
- [Native Qwen integration](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v161/RESULTS.md)
- [Receipt-based completion](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v164/RESULTS.md)
- [Granite compatibility](https://github.com/manbhavsingh/runtime-safety-monitoring-llm-agents/blob/d47fd6ecb1134f0c729a5fb69b90082c34f1d08e/experiments/v167/RESULTS.md)
