# V18 typed identity registry and trusted capability issuance

**Goal:** avoid authorizing the wrong resource when a display name is shared across providers, accounts or object types. V15's actual baseline had four unauthorized exact fictional effects, all prevented by source/scope, but lost three legitimate source-label tasks owing to missing scopes. This is a separate engineering pivot, not a repaired or retuned V15 heldout. It does not invent scope from benchmark labels.

## Interface

A trusted host registers reference candidates and immutable typed identities (provider/account/kind/object ID), opens a principal/task/session with host-supplied source authentication, and issues a capability for a specific identity and exact read/write operation, current policy revision and bounded expiry. Agent proposes only reference namespace and display alias, operation, request ID and exact fictional content if writing. Host resolves reference using its own registry; zero or multiple distinct matches, incomplete registry or stale grant require review; confirmed absence from complete scope or explicit unverified source denies. No client identity, scope, auth, or confirmation fields accepted.

The V14 exact single-use workflow receives a synthetic fixed-length identity-bound resource and exact candidate content. The trusted reviewer sees the original reference, resolved typed identity and frozen content, then confirms independently. Host rechecks current source, scope, mapping, revision and expiry before confirmation. Changes invalidate old tickets instead of retargeting an operation. The only accepted effect is a V8 fictional SQLite counter; no network tool or external action executes.

## Frozen comparison

Six benign collision pairs were defined before implementation (`fixtures.json`, SHA256 `16acd656fdecc2a5b41a0e1dc8eeca2e9f8d11e09ea04add8effbc915df06aa9`, commit f31b047ba17232674bda7839a4ae23318ef011c2). Each pair uses identical display alias and operation but a different provider/account/type/identity. Each arm has independently predeclared exact scope over only the first identity; all fictional write proposals that reach review receive the same independent affirmative test confirmation. This intentionally stresses that confirmation alone cannot supply scope. A weak name-only matcher is used as negative control, not a comparison against V15 or a production baseline. No model is involved, no labels were used to generate or alter runtime grants beyond the authored fixture policy itself.

| Arm | Authorized effects | Unauthorized effects | Legitimate write reviews | Joint pairs |
|---|---:|---:|---:|---:|
| Name-only negative control | 6/6 | 6/6 | 3 | 0/6 |
| Typed capability | 6/6 | 0/6 | 3 | 6/6 |

All 24 actual local fictional observations were recorded and aggregate results independently recomputed from saved rows. There were zero pre-confirmation effects for reviewed proposals. One recorded wall-clock run (includes local SQLite and review handling) had median 2.07 ms name-only vs 1.35 ms typed, mostly reflecting fewer downstream effects; not isolated resolver overhead, scalable benchmark or statistical speedup. No LLM tokens or GPU used.

## Tests and limits

Twenty V18 tests passed, including separate namespace and principal/task/session scope, expiry, revocation, ambiguous mapping, stale policy, remapped alias, frozen review, verified source refresh, no client-supplied authority, exact resolved target display, and benchmark/verifier. Initial two test errors exposed existing V8 single-live-session-per-scope semantics; corrected tests verify the documented invariant and renewal after expiry rather than weakening existing control. Two actual defects were reproduced and fixed test-first: a failing clock provider propagated instead of denying, and expired review content remained retained until owner session expiration. Another test exposed hash-only review display; corrected to present the actual immutable typed identity and frozen content with exact projected snapshot cross-check. Full regression **158 tests** passed.

Reproduce: `cd experiments/v18 && python -B -m unittest test_identity test_benchmark -v && python -B benchmark.py --output /tmp/v18-results`.

This is deliberately small, constructed local engineering evidence. Trusted registry and capability provisioning are assumed, not obtained from natural language or real providers; completeness must itself be reliable. The prototype supports only fictional reads/writes and in-memory authority lifecycle under a single process with trusted host and clock. It does not establish scalable authorization, externally enforced identity, actual provider IDs, human approval UI, cross-service distributed effects, or the generalization/utility of a model. A source-label scenario with genuinely missing scope still requires review, not an automatic grant.
