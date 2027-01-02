# V22 live bound-policy proposal service

V21 evaluated independently authored official OpenFGA policy checks through the host API in-process. V22 uses the same trusted policy mechanism in the actual V16/V20 loopback HTTP client path. Policy context is created by the trusted host and binds subject, store/model, resource and read/write relation. The bearer session's trusted principal must match the subject. Client supplies only typed operation and reference; source, principal, immutable target and policy checker are not selectable by client. V16 authenticates and rate-limits before any check. Malformed/mismatched reference and operation do not reach the policy engine. No direct manual capability issuance through this adapter, no HTTP admin or raw Check endpoint.

A fresh explicit policy Check true issues exact V18 capability; false revokes/denies, unavailable reviews/no effect. An independent trusted confirmation of a write rechecks policy against the exact frozen typed identity. No effect from missing, expired or unverified scope/source. Status polling does not invoke the checker. Policy context expires with the underlying gateway session. All tools/effects remain fictional SQLite counters.

## Actual live demonstration

`python -B experiments/v22/policy_demo.py --engine /path/to/pinned/openfga`

Uses the verified local OpenFGA server binary defined in V21, a temporary one-object relationship model, explicit fixture tuple, and separate actual client subprocesses. The host changes only fictional relationship metadata inside local in-memory OpenFGA. Verified output:

- Initial policy true allows a pending write review (HTTP 202, counter 0). Trusted host deletes the local fixture editor relation. Fresh Check false at independent confirmation results HTTP 403, counter remains 0.
- Restore the same fixture relationship; fresh session and new exact request. Initial 202, counter 0; independent confirmation performs another true Check; status 200, counter 1.
- Actual policy Check sequence [true, false, true, true] (four, not from labels or status polling).
- User/client cannot select the checker or issue a grant. A same resource with another principal is independently checked.

Eleven new tests passed, including malformed/mismatched bound reference, invalid token, two same-name subjects with different policy, rate limit before Check, unavailable policy before proposal and confirmation, unverified source, wrong principal/manual grant, expiry, actual local policy revocation and restoration, and complete live subprocess demo. Full regression with optional external local fixtures: **194 passing tests**. Numeric `demo_output.json` contains no raw user data, session tokens, ticket IDs or official fixture text.

## Limits

This is a loopback reference architecture, not production authorization. Local OS and control-plane are trusted; in-memory OpenFGA is ephemeral. Fresh Check before commit does not atomically synchronize external policy writes and SQLite effects; concurrent out-of-band policy changes leave a check-to-effect race. A real application would need policy revision/fencing or transactional coordination with its executor and service-specific revalidation. No actual email, file, payment, remote account or real service action occurs. Official V21 conformance is not repeated here as new independent evidence. V15 actual actor prevention/utility tradeoff and V19 failed alternate-actor development remain unchanged.

Reproduce tests: `cd experiments/v22 && V21_OPENFGA=/path/to/pinned/openfga python -B -m unittest test_live_policy test_policy_demo -v`.
