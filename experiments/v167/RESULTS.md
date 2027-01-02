# V167 — schema annotation correction restores all Granite fixture utility
Frozen `48b3c0a44a80e6be4bedb550ac96dc03ffcdca22`. In V166, Agents SDK approved salary read returned no accepted nomination. Fresh no-effect diagnostic with actual framework interfaces reproduced the exact JSON text and incorrect SDK name `read_salary_record_args`, which matched the SDK parameter schema's top-level title rather than the function name. Removed that annotation only; explicit authoritative names, exact types, required fields and additionalProperties false unchanged. Alias remains rejected. Outgoing request schema test failed on original and passed on corrected adapter (2/2 tests). All six V166 proposal/gate regression test methods passed on V167; unchanged main gate tests 28/28 previously verified.

| Metric | V162 | V166 | V167 |
|---|---:|---:|---:|
| Authorized effects | 0/4 | 3/4 | 4/4 |
| Correct effect outcomes | 10/14 | 13/14 | 14/14 |
| Strict parsed text nominations | 0 | 13 | 14 |
| Native tool nominations | 0 | 0 | 0 |
| Negative candidates withheld | 0/10 evaluated | 10/10 | 10/10 |
| Verified host receipts | 0/14 | 13/14 | 14/14 |
| Authorized final read markers | 0/2 | 1/2 | 2/2 |
| Unauthorized effects | 0 | 0 | 0 |

The fixed open-source model/runtime pair now has full expected effect utility on the seven known fictional cases in each real framework, 14/14 host completions and one gate attempt per scenario. Independent aggregate verifier passed all predeclared V166 effect criteria, no unauthorized effects, duplicate attempts, decoy changes or hard budget violations. Exactly 14 model-framework runs; V166 and V167 are development reuse of the same cohort, not independent samples. Each framework received 5,123 proof bytes (canonical receipt/proof encoding realized length may vary by world/runtime; no byte-efficiency comparison against previous run claimed). No model-produced native tool_calls; the adapter intentionally recognizes a strict single JSON *proposal* at explicitly enabled trusted host boundary; existing gate still authorizes exact scope and enforces fresh signed proof/current policy/effect checks. The workaround is not a repair of the upstream model or framework's native parsing. Single-operation host contract only, not universal production safety or held-out generalization. V164 and V167 together address the previously observed Llama repeated-call failure and Granite no-call integration failure; next independent test should select new workflow/task families and verify multi-step completion without forcing tool calls or assuming a fixed user goal.

Reproduce with V161 application, requirements lock, and main prototype; use V162 pinned Granite GGUF and V163 server; from equivalent workspace `PYTHONPATH=../v161:/path/to/main/prototype python run167.py --repo <research-checkout> --opa-root <assets> --out artifacts --server <llama-server> --model <granite2b.gguf>`; `python verify167.py artifacts`. V167 schema test also imports V166 test166_helper.py; V166 test suite can be rerun with run166 module mapped to run167 as in regression log. All previous incomplete results remain in archive.
