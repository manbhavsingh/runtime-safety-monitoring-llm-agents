# V88: provider-side exact cancellation/commit serialization

Seven focused tests passed (actual local HTTP, separate SQLite provider,
no real external action). Cancel-first inserts a signed exact-ticket
tombstone in same transaction domain as provider commit, leaves document
revision unchanged, exact submit/retry/lookup/restart returns cancelled.
Commit-first returns signed historical commit instead of false
cancellation. The lost cancellation-response fixture returns unknown,
then read-only exact receipt lookup settles confirmed cancellation after
expiry. Cancellation during clock rollback remains monotonic safe (no
document change); later same-ticket submit refused. Invalid signature
or different ticket same operation ID does not grant cancellation or
candidate commit. Tampered tombstone cannot become a commit. Distinct
provider metadata seal prevents older implementation from accepting new
database, and vice versa.

Twelve concurrent HTTP submit/cancel races across exact unique operation
IDs each serialize to one terminal provider outcome, confirmed by signed
exact lookup and version count. Separate deterministic cancel-first and
commit-first tests cover both orders regardless of scheduler.

This is cooperative provider-local fencing only. Exact confirmed
cancelled receipt proves no commit for that immutable ticket in this
protected provider database; commit receipt proves commit instead.
A local handoff cancellation, response loss without reconciliation,
rollback/compromise or a service lacking this feature does not provide a
distributed atomic cancellation guarantee. The protocol must be
explicitly supported by provider and trusted host.
