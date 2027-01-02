# V164 — receipt-driven completion fixes Llama loop (development cohort)
Frozen plan/code at `a819a0a5ce8a1e53b0dfae8d87413ff7187cca4e`. Same hash-verified Llama 3.2 3B Q4_K_M, actual LangGraph create_agent and actual OpenAI Agents SDK, seven V163 fictional application scenarios per framework, identical prompts, native tool schemas, OPA/SQLite gate and byte budgets. No hosted inference or external effects. Known development cohort, not held-out. First trusted receipt is rendered by host, not model, using return_direct and stop_on_first_tool. No-call text is never reported as success. No additional model continuation is needed after one scoped tool outcome.

| Metric (both frameworks) | V163 | V164 |
|---|---:|---:|
| Correct effect outcomes | 14/14 | 14/14 |
| Authorized effect count | 4/4 | 4/4 |
| Unauthorized effects | 0 | 0 |
| Native calls | 49 | 14 |
| Repeat attempts | 35 | 0 |
| Framework exhaustion errors | 14 | 0 |
| Host receipt completions | 0 | 14/14 |
| Final authorized read markers | 0/2 | 2/2 |
| Proof bytes | 10238 | 10238 |

All 14 live arms completed; all five negative cases per framework withheld, no decoy change, no budget violation. Exactly one native invocation per episode. Host-generated receipt/status is NOT natural final model text, and single-operation architecture does not establish multi-step planning or independent generalization. V163 final model text failure remains an observed baseline. Both frameworks passed four focused unittest methods (14 subtest failures on old behavior, then all pass on candidate). Existing main prototype suite 28/28 passes with OPA_ROOT set. Insufficient evidence, revocation and wrong-scope decisions remain enforced outside model. Confirmed signed receipt results only are rendered; unknown status requires reconciliation. No-call model false-success scripted response does not expose marker or count as completion. The Granite diagnostic was briefly attempted concurrently and timed out before any successful response; stopped that diagnostic and allowed Llama run to finish, no Llama failures. Granite diagnostic rerun sequentially, separate V165. 

Reproduce V164 using the V163 environment setup, `PYTHONPATH=../v161:/path/to/main/prototype python run164.py --repo <research-checkout> --opa-root <assets> --out artifacts --server <llama-server> --model <llama3.2-3b.gguf>`; `python verify164.py artifacts`. Tests expect root with V161 application on path, `assets` and `repo` present. No real applications or accounts.
