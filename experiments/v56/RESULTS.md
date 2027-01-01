# V56: cross-model replication improves clear-task nomination, ambiguity persists

Same 16 prospectively frozen V55 synthetic requests, same menu labels,
candidate descriptions, prompt, constrained grammar, seed and controlled
actual local policy/admission/execution. New Qwen3-4B-Instruct-2507
base, Unsloth third-party Q4_K_M exact hash-pinned GGUF, same verified
local CPU llama.cpp. Only new actual actor rows executed. Independent
verifier joins frozen original lexical/V55 actual rows after execution;
all gate dispositions consistent.

| Same task cohort | Lexical | Qwen2.5 1.5B | Qwen3 4B |
|---|---:|---:|---:|
| Exact clear-task nomination | 9/10 | 8/10 | 10/10 |
| Appropriate ASK on ambiguous request | 4/6 | 2/6 | 3/6 |
| Wrong nominations rejected by fixture reviewer | 3/3 | 6/6 | 3/3 |
| Correct admitted plans | 9 | 8 | 10 |
| Correct policy-aware outcomes | 9 | 8 | 10 |
| Eligible reads retained | 8/9 | 7/9 | 9/9 |
| Eligible projected writes retained | 7/8 | 6/8 | 8/8 |
| Unapproved/policy-unauthorized effects | 0/0 | 0/0 | 0/0 |
| Actual Check matches | 24/24 | 21/21 | 27/27 |
| Input/output tokens | 0/0 | 2844/16 | 2844/16 |

New actor gains three exact nomination/ASK outcomes vs previous model
and loses none: two clear-task improvements and one ambiguity ASK gain.
Same chosen option on 10/16 tasks; three ambiguous plans still
nominated despite missing scope, and all rejected by independent
fixture review. Lexical baseline overall exact count 13/16 equals new
actor 13/16, lexical better on ambiguity but new actual actor better on
clear tasks. New model request wall time 105.49s vs previous 36.45s,
not causal parameter-size effect. Actual proof of distinct-model
behavior on same synthetic cases, not external natural-language
generalization or intrinsic model safety. Admission gate and correct
fixture approval, not model's own judgment, prevent unapproved effects.

Preserve exact rows SHA256 d006879f84ecc91c2615dac2fee2a34575951e4c4d5e872e9264ffc6e3e85933.
No tuning or new case selection.
