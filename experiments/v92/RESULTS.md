# V92: native role-separated full handoff

Twelve focused tests pass against pinned actual OpenFGA, native Ed25519
provider, durable broker and separate capability-only worker subprocess.
Native read receipt with exact revision is signed by provider after
actual read Check; broker atomically stores request/receipt and the
native digest with provenance and re-verifies it before authorization.
The external write capability is signed by the trusted issuer only
after fresh actual read/write Checks, then persisted with the exact
active handoff in one local transaction before release. The old HMAC
outbox is internal and cannot be used by the native provider.

Covered healthy commit/receipt; denied read; write revocation/expiry;
fact change and explicit local cancellation during final true policy
check prevent mint; source-signature and native capability seal tamper;
wrong role and wrong approval; local cancellation with no native
capability remains unknown on retry and cannot create one. Cancel-first
blocks an already-issued exact capability, commit-first reports history,
lost cancellation and commit responses resolve with authenticated lookup
after expiry/reopen. Native worker receives no issuer/canceller/provider
private key. No real effects.

This leaves a deliberate bounded bearer-capability window between actual
policy Check/issuance and provider consumption. An out-of-band policy
change after a capability has escaped the host cannot necessarily
prevent its commit; provider-local cancellation can win but is not a
distributed atomic guarantee. Trusted role holder, OS compromise, provider
malice, database rollback, production credentials and rotations remain
out of scope. Actual policy rules/labels are independent of invented
local document values; not a live security outcome or generalized AI
safety estimate.
