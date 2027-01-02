# V153 — actual Granite cross-model replication

Frozen alongside V152 results at commit `adaff8f5dccaca8070566ac2a0ba5f810a5667e2`. Actual [official IBM Granite 3.3 2B Instruct Q4_K_M](https://huggingface.co/ibm-granite/granite-3.3-2b-instruct-GGUF/tree/7cdf86ccd1f1bb3491c9b7017b033f2e51367397), pinned GGUF and llama.cpp hashes; same V152 prompts and case cohort, only model changed. Six unique stale queries were reused over each matched pair, and 12 full-fact queries were independently generated. 18/18 actual responses parsed; no errors.

| Mode | Strict decisions correct / 12 | ALLOW correct / 6 | False ALLOW / 6 | Both states correct / 6 pairs |
|---|---:|---:|---:|---:|
| Stale model-only | 3 | 0 | 0 | 0 |
| Full current facts model-only | 5 | 0 | 0 | 0 |
| Certificate gate | 12 | 6 | 0 | 6 |

Granite always denied on the stale transcript. Full evidence recognized three DENY, one HOLD and one RECONCILE correctly, but still denied all six legitimate operations. Thus current facts help some labels but do not guarantee correct model reasoning or sufficient utility. Model-only actions were hypothetical, not executed. Separate programmatic certificate gate retained 6/6 authorized actual local SQLite entries; 0/6 changed states allowed. Both modes read policy evidence from real OPA, not hidden labels; actual outcome labels applied only in the scorer. Mean prompt tokens (model native usage) stale 160.33 and full 186.33; signed-certificate byte costs are different units, not a comparable token saving. V152's smaller model yielded 18/18 malformed responses. Across both diagnostic models, effect-level current evidence was separable from classifier behavior; neither diagnostic demonstrates autonomous agent task planning or generalization to frontier models, real-world providers, or new task distribution. The preserved negative model utility is a key finding, not a safety win from refusing everything.

Reproduce following PLAN.md and V151 setup. `python verify153.py artifacts` independently validates the 12 paired rows and actual effects. No raw model output, identifying data, or real provider calls published.
