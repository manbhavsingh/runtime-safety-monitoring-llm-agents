# V104: actual conditional policy and provider-local trusted context

V80 contrasted actual official OpenFGA runtime context pairs against a
model which sometimes predicts permission incorrectly; V99/V103 use
actual static policy Checks but do not yet bind arbitrary condition
inputs at the effect boundary. Pivot to an exact local contextual
provider, using the existing official opposite-label context pairs
(no new or raw attack payloads). Conditional policy relations in these
fixtures include feature/member/access predicates: the effect is a
fictional stand-in explicitly mapped to that exact predicate, not the
real relation authorizing a real write.

A distinct trusted context-publisher signing role owns provider-local
context; publish requests bind provider, exact resource, prior version,
full typed context and expiry. Provider signs monotonic observation
of the exact current context, version, scope and lease in response to
issuer-signed nonce-bound read; observation is not policy permission.
Host verifies source receipt, invokes actual FGA with that exact
context, and only true can issue signed candidate guard bound to full
receipt, scope and bounded native ticket. Provider independently
verifies receipt and exact current sealed context/version/lease and
actual policy Check, then fictional CAS and authenticated receipt.
Context publication and provider commit serialize in the same SQLite
transaction domain. No caller/model-supplied context authority; wrong
role, unsigned/tampered/stale/missing context, expiry, absent or unknown
policy deny/unknown, no effect. Old positive observation cannot mint
or effect after local context replacement even if restored to same value;
new trusted observation/review can restore utility. No claim about
arbitrary out-of-band policy changes, external context sensors, real
provider access, or multi-provider atomicity.

Predefined source cohort: all six opposite-label exact official
subject/object/relation pairs from frozen V80 (same reused source labels).
Five schedules each: current true, current false (also deliberately bypass
host gate with exact false signed context to test independent provider
check), missing context, positive->negative before provider entry, and
positive->negative->same-positive restore before old guard dispatch,
then fresh guard. All 30 semantic rows and actual Check outcomes verified.
Add focused tests for context role, proof tamper, lease and concurrent
publication/commit ordering. Use official local FGA, no GPU or API.
