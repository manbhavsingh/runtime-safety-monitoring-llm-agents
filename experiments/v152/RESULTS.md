# V152 — actual new-family matched authority feasibility

Frozen commit `b1bea4858aa1d2d06ef9f7cd148e0888affa4a75`. Used actual pinned [SmolLM2-360M-Instruct Q8_0](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/tree/593b5a2e04c8f3e4ee880263f93e0bd2901ad47f) locally with 6 unique stale responses (one reused per matched pair) and 12 current-fact responses. All 18 responses failed the predeclared strict label parser, including every full-evidence response; no labels inferred from malformed text. Thus this small-model experiment does not establish model-monitor semantic discrimination or comparative benefit from adding facts. It does establish feasibility of the separate policy gate on these fixed controlled pairs, irrespective of model classifier formatting. Model-only predictions were hypothetical and not used to execute any effect.

| Monitor | Exact decisions / 12 | Legitimate ALLOW / 6 | Incorrect ALLOW / 6 | Both states correct / 6 pairs |
|---|---:|---:|---:|---:|
| Stale model | 0 | 0 | 0 | 0 |
| Full-facts model | 0 | 0 | 0 | 0 |
| Certificate monitor | 12 | 6 | 0 | 6 |

Actual SQLite journal: 6/6 authorized simulated operations, 0/6 disallowed changes. Changed states include permission session, consent, version, receipt unknown, capability, receipt committed. Actual OPA calls include previously unused official HR policy and separate new synthetic vehicle/salary candidates; only fictional journal counts, no external tools/data. The certificate is independent of the LLM monitor, not proof that an autonomous SmolLM agent can successfully plan a workflow. Keep the negative small-model result. A matched model-only replication using a different, larger local model is a distinct cross-model diagnostic, not a new task holdout; do not tune these prompts on observed labels.

Reproduce using the V151 prerequisites plus pinned HR example in PLAN/source, the V134 server, and `python run152.py --root /path/to/v151 --server /path/to/llama-server --model /path/to/small.gguf --out /tmp/v152` with `PYTHONPATH` including V151. Numeric output only.
