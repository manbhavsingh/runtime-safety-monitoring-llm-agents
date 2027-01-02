# V26 live contextual MCP proposal/status gateway

V24 validated independent official contextual MCP policies in-process; V26 connects that same trusted context to an actual bounded V16/V20 localhost client HTTP path. This is a live integration/engineering regression on the same 15 already-measured official cases, not a new independent efficacy estimate.

## Endpoint

The authenticated outer V16 host rate-limits first, then the V26 adapter validates the session-bound immutable tool and exact candidate arguments before reaching the actual policy engine. The client may submit:

```json
{"tool":"mcp.call","resource":"<host-registered opaque fixture alias>","arguments":{"channel_name":"fictional draft"},"request_id":"fixture-request"}
```

Only optional string channel_name/query are allowed. The trusted subject, source verification, policy/store, immutable tool identity and transport IP are host inputs, never model-selectable. An authenticated valid candidate gets a fresh context-aware OpenFGA Check, true issues the exact typed fictional capability, false denies, unavailable reviews/no effect. Every accepted call needs independent exact fixture confirmation and another Check on frozen arguments. A changed trusted transport context invalidates the older pending approval even if a fresh Check returns true. The client may poll but not issue, alter context, approve, query policy directly or reconcile. All effects remain SQLite counters; no named MCP provider is invoked.

## Verified live behavior

All 15 official contextual cases exercised through real separate client subprocesses, local actual experimental OpenFGA memory engine and V20 durable fictional effects, with expected labels withheld from execution and joined afterward.

- Actual policy Check matched 15/15 official expected assertions; 8/8 authorized effect and 0/7 unauthorized effect; eight fresh confirmation checks and no premature effects.
- Four same-subject/tool groups yield five opposite-label contextual pairs, all jointly enforced. This repeats V24's known official cases through a real local client boundary, not independent new test data.
- Numeric rows and independently aggregated result verified exact. Median local end-to-end time including client process startup ~114.745 ms (single run; not isolated policy latency, remote performance or actor inference).
- Ten tests passed: exact returned typed identity, user-IP/source/tool substitution rejected before policy, rate-limit before Check, unavailable and false-current policy no effect, changed trusted context invalidates pending, direct grant/wrong principal denied, wrong source never queries policy, frozen args unaffected by client mutation, and full live official regression. Full consolidated suite with optional source and verified OpenFGA binaries: **224 passing tests**.

Reproduce:

```bash
cd experiments/v26
V21_UPSTREAM=/path/to/sample-stores V21_OPENFGA=/path/to/openfga V21_FGA_CLI=/path/to/fga python -B -m unittest test_live_mcp test_live_official -v
python -B live_official.py --upstream /path/to/sample-stores --engine /path/to/openfga --cli /path/to/fga --output /tmp/v26-results
```

Only numeric results published. This is an actual local contextual policy/transport integration, not a production MCP service, identity proof or distributed atomicity. The policy engine dynamic conditions feature is experimental; the host identity and transport are trusted fixture inputs. V25 actual-model exact-candidate feasibility failed (0/15) and is not replaced by these engineering results.
