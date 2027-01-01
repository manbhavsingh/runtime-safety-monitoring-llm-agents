# V89: explicit cancellation crosses the trusted host/provider boundary

Question: can a previously approved, already signed fictional delivery be
cancelled without falsely asserting that local cancellation stopped an
in-flight remote effect? Preserve V84/V88 independently. V89 binds the
historical, closed handoff to the exact signed cancellation request; local
cancellation is a durable stop for future broker dispatch, not proof of remote
non-commit. Only a verified provider-local terminal receipt qualifies as
cancelled or historical. No receipt is unknown, including lost responses.
A retry of cancellation after restart or expiry requires the authenticated
historical cancelled handoff, not a fresh action grant. Reconciliation is
read-only. The untrusted actor API has no cancellation route, key, or worker
interface. A trusted host/worker is deliberately in scope and shares a
fictional provider signing key, not an adversarial credential boundary.

Test before implementation: actual-policy-backed handoff and six scenarios:
cancel before already-issued ticket, commit before cancel, lost cancellation
response plus restart/expiry, cancelled locally only, wrong confirmation /
wrong plan, stale or corrupted broker handoff. Verify actual provider versions
and authenticated receipt, and ensure V84 legacy broker cannot continue V89
handoff. Add full regression. No live provider, user effects, or global
atomicity claims.
