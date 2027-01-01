# V95: current full guarded native delivery architecture

Sixteen focused integration tests pass. Actual pinned OpenFGA read and
write decisions, native signed revision provenance, context freshness,
closed-actor explicit handoff, durable exact guard+capability pair,
issuer/canceller/receipt role separation and one-shot capability-only
worker are combined with cooperative provider's fresh direct policy
Checks. Pair is minted in a single broker transaction, only after actual
fresh Checks; scope derived from approved task, exact authority and
resource mapping, not the actor. Native provider disables unguarded
replace route. Signed cancellation and historical receipt remain exact.

Tests include stable commit and historical lookup, actual read denial,
policy revoke/expiry before mint, actual revoke after mint but before
provider entry prevents commit, changed fact or explicit cancellation
during final true host Check prevents mint, tampered native source or
pair refuses further release, wrong key/confirmation, prior local stop
with no pair unknown, signed cancel-first fences the pre-issued pair,
commit-first truthful history, lost commit/cancel recovered after expiry.
The guarded worker receives no private key, and altered guard/bare
ticket fails. Already committed history is still authentic after actual
read/write revocation.

A deliberate residual race repeats V94: actual policy revoked immediately
after the final true provider Check yet before commit, and candidate
commits. This is not a production-ready cross-system atomic guarantee.
Trusted policy, trusted issuer/canceller, cooperative provider, clock and
OS, pinned code and no full durable storage rollback are assumptions.
All effects fictional local document revisions, no external actions.
