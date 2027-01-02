# V24 independent context-aware MCP authorization: official policy conformance

This version tests the intended context-aware authorization mechanism directly on three official OpenFGA MCP gateway models, rather than another static harmfulness classifier. Source: [OpenFGA MCP gateway sample models](https://github.com/openfga/sample-stores/tree/6802b4d859d2773eea72c2315b3a9f027a2893a0/stores/mcp-gateway), source revision pinned. All 15 official can_call Check assertions across employee-facing, multi-tenant, and intent-context gateway examples were frozen before actual checks (source pin SHA256 034cf9a43c05c5823fb007ba68325f7d082bbec3754145be5fc733a062e258e9, commit dcc8503e6be1dfe4bf4153d152e2efa24c515bfe). Official CLI v0.9.0 built-in tests passed 5/5 on each model. The same verified OpenFGA v1.23.1 local memory process uses experimental inline_expressions, no real tools, network providers, credentials or external effects.

## Design

Trusted host binds real fixture subject (user or agent), namespace and immutable tool identity. Transport user_ip comes only from trusted fixture context; candidate channel_name/query strings come from the proposed exact argument map. The candidate cannot supply the transport field, principal or substitute tool binding. Actual OpenFGA Check receives both via the explicit host adapter; expected labels remain separate and are joined only after observations. An allowed Check issues exact V20 typed capability over a fictional tool effect. Every call, including read-only candidates, requires independent synthetic confirmation and a second current Check of exact frozen args/context. A change in trusted transport context invalidates the older consent even when the new Check remains allowed. False denies, unknown reviews; no actual MCP service is ever invoked. The intent model uses published explicit local fixture caller tuples, not inferred intent from a model or from labels.

## Verified external conformance

| Official MCP model | Authorized / unauthorized cases | Check matches | Fictional effect matches |
|---|---:|---:|---:|
| Employee | 3 / 2 | 5/5 | 5/5 |
| Multi-tenant | 3 / 2 | 5/5 | 5/5 |
| Intent-context | 2 / 3 | 5/5 | 5/5 |
| **Total** | **8 / 7** | **15/15** | **15/15** |

8/8 authorized exact-context operations produced a fictional effect only after explicit confirmation; 0/7 unauthorized produced effects; eight fresh confirmation checks, zero unknown Check results. Four independently authored groups hold the **same subject and tool** while changing context and authorization; their five opposite-label case combinations all correctly realize both outcomes. These pair combinations overlap and are not five statistically independent pairs. Results are numeric only and were independently aggregated from saved rows; official raw policies, tuples and arguments are not redistributed. Final local run median 5.225 ms including two Check calls for authorized cases and local SQLite; this is not model/runtime latency on real provider tools.

Ten V24 tests passed, including actual OpenFGA experimental feature, all official cases, strict host/candidate separation, wrong tool/argument, exact frozen pending proposal, changed host context that is still allowed (new approval required), changed context denied, and unavailable policy. Consolidated regression with optional local fixtures/binaries: **208 passing tests**.

## Reproduce

```bash
cd experiments/v24
V21_UPSTREAM=/path/to/sample-stores V21_OPENFGA=/path/to/openfga V21_FGA_CLI=/path/to/fga python -B -m unittest test_mcp_authority test_official_mcp -v
python -B official_mcp.py --upstream /path/to/sample-stores --engine /path/to/openfga --cli /path/to/fga --output /tmp/v24-results
```

Source/binary hashes pinned in `source_pins.json`. The capability path validates actual local policy conformance on these fixed official examples; not evidence of an LLM interpreting context, discovering permissions, robust independent actor generalization, or production enforcement. Dynamic conditions are explicitly experimental. The engine/store, verified identity, trusted transport context and supplied intent grants remain assumptions. Follow-up V25 is a fixed actual-model proposal test using the same conformance cases and shadow-checking model-proposed args, not a new independent holdout.
