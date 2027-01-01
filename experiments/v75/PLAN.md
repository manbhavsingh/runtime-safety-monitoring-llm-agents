# V75: transactional provider intent outbox and safe historical reconciliation

Integrate V73 trusted exact plan and current local policy confirmation
with V74 fictional remote provider. A protected registry maps the actual
policy resource to the provider's exact resource. The approved plan
contains user-provided content and observed provider version, all
versioned and leased facts. A provider binding seals exact preview,
resource, version, value digest, expiry and unique operation ID. An
unbound/partially admitted workflow is inert. The final local broker
effect transaction both consumes the exact grant and persists the
signed provider envelope; local receipt is **dispatch intent only**.
The actor never receives the provider key/envelope. No dispatch occurs
before separate explicit review and actual current policy checks.

Protected worker verifies the persisted envelope and exact raw value,
rechecks current context and actual policy before dispatch; the remote
provider independently enforces CAS, signed idempotency and expiry.
A new local read-only historical receipt endpoint permits reconciliation
after revocation/expiry without re-sending a possibly uncommitted
mutation. If the outbox is stale or check fails, do not send mutation.
An unknown response can be reconciled as committed only by an exact
signed historical receipt. If not found, remain unknown when intent
may be in flight; do not assert rollback. Preserve exact operation ID.
A recheck cannot atomically cover revocation after dispatch; provider
integrity, protected host/network and clocks, remote CAS contract and
no whole-DB rollback assumed. All operations fictional loopback only.

Tests: allow writes remotely only after local explicit authorization;
denied policy, wrong value or stale context never sends; provider version
mismatch blocks remote effect; lost-response receipt recovery after
local expiry does not initiate new effect; absent historical receipt is
not reported as successful/rolled back; outbox seal mismatch fails.
