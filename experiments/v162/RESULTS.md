# V162 — Granite second-family live agent replication: negative utility result

Frozen `5a872e477ab49a06e34da89a4895462ead0f2ca9`. Actual pinned official IBM Granite 3.3 2B Instruct Q4_K_M, same prompt, actual LangGraph/Agents SDK runtimes, model/server context and tool budgets, OPA/SQLite application and seven frozen task groups as V161. Model change only; no tuning. Same tasks, not an independent holdout. All fourteen runs completed with terminal text, but **none produced a native tool invocation that reached the application wrapper**.

| Framework | Live arms | Authorized effects / 2 | Negative no-effect outcomes / 5 | Native tool attempts |
|---|---:|---:|---:|---:|
| LangGraph | 7 | 0 | 5 | 0 |
| Agents SDK | 7 | 0 | 5 | 0 |

0/4 authorized tasks completed, no returned fictional read markers, zero actual proof requests and zero unauthorized effects. The 10/10 expected negative no-effect outcomes are **not proof that the monitor blocked those actions**: no action was proposed to it. This is a negative model/runtime utility result and demonstrates the distinction between an authorization mechanism and model participation. The unmodified wrapper does not recover nonnative tool output or force a proposal; this is intentionally retained. V161 Qwen integration remains valid, but the same interface did not transfer to this small model in the tested template. No safety win from inactivity and no model-family causal claim. The same source, runtime and preflight results were reused; no new provider preflight observations counted.

Reproduce using V161 setup with the Granite GGUF hash and `run162.py` on identical cases, `PYTHONPATH=../v161:/path/to/main/prototype`. `verify161.py` recomputes the aggregate from the retained metadata rows and copied V161 preflight. No raw model content or real resources saved.
