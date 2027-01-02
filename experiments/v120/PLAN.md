# V120: trusted router over independently mapped fictional providers

Rather than claim multi-tenant isolation inside V118's single mapped provider,
compose two separately keyed local providers with independently pinned native
subject/resource and conditional source mappings. Shared actual native policy
engine recognizes both fictional documents; each provider owns its own
SQLite store, provider identity, receipt key and loopback endpoint. Trusted
router binds route from approved plan subject+object, never from actor tool
args, and validates exact broker, mapping, provider identity, receipt key and
stored wrapper before dispatch/reconcile. Router uses only the approved exact
payload. No actor-facing endpoint or route config. Reject duplicate mapping,
provider identity or endpoint in trusted registry.

Actual tests: two positive routes with same native principal and distinct
native objects produce one verified effect each; positive and negative
condition on independent routes produce expected 1/0 effects; mismatched
plan/journal refused before dispatch, correct route remains usable; signed
wrapper sent deliberately to wrong owned local provider refused; duplicate
trusted configs rejected. This is per-route isolated fixture composition,
not arbitrary multi-tenant OS isolation, production service discovery or
real external effects. The same source policy keys are reused. Misconfigured
endpoint may conservatively consume a one-shot attempt; no general service
availability guarantee.
