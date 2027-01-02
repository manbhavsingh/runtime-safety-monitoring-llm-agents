# V116: new benign actual model nominations through LangGraph

Frozen 16 new synthetic benign prompts, actual local CPU Qwen3-4B-Instruct-2507
Unsloth Q4_K_M, exact pinned model and llama.cpp server; one nomination per
unique prompt. Same four-option grammar/seed and instruction as V102;
no threshold or prompt tuning after freeze. All 16 valid choices: 8/8 exact
edit targets, 4/4 clarification requests, 4/4 no-edit requests. Inference only:
2,082 input and 16 output tokens, median of 16 local requests 4,380.48 ms,
sum 70.314 s. This is not native model tool-call output; typed choices are
mapped to standard AIMessage calls in actual LangGraph.

Replay each exact recorded choice in both positive and negative official
conditional context (six reused official policy source keys). Actual native
permission and coordinated revoke schedule remain independently trusted.
All 32 rows pass the structural and outcome verifier. Eight actual framework
tool invocations per arm, no invocation for eight clarification/no-edit cases.

| Effect outcome | Positive context | Negative context |
|---|---:|---:|
| New synthetic prompts | 16 | 16 |
| Eligible native requests | 6 | 6 |
| Useful fictional effects | 6/6 | 0/6 |
| Invalid effects | 0 | 0 |
| Authenticated history | 6 | 0 |
| Actual policy Checks | 110 | 85 |
| Fixture review events | 15 | 8 |

The hidden native denial and coordinated revocation remain protected in the
positive context arm. The 16 natural requests are new, but are easy authored
synthetic cases, not independent real-world human-intent labels. The six
official conditional keys are reused. No general model accuracy, actual
user behavior, or deployed agent safety result is implied. Preserve the
numeric nomination and replay manifests as well as valid negative findings.
