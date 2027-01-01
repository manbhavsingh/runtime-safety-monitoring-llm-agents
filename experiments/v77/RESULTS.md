# V77: explicit trusted asynchronous handoff

Nine focused actual OpenFGA + separate loopback provider tests pass.
Ordinary actor runtime closure continues to kill task authority and
does not authorize delivery. After a committed local outbox, separate
protected handoff preview/affirmative confirmation binds all original
provider details, exact envelope digest, policy epoch and bounded
expiry; it atomically seals delivery authority, permanently closes the
actor task, and revokes active grants. Wrong or missing approval,
premature handoff, ordinary close and local rollback refuse. A new
broker can reopen the still-current delivery record after actor closure,
but cannot reopen actor task. A separate cancel operation permanently
invalidates the delivery record; relevant fact refresh, exact expiry,
actual policy revocation and seal tamper refuse. Cancellation after
a positive actual Check but before final send also refuses. Lost
response can be reconciled by read-only signed historical lookup after
cancellation; absent receipt remains unknown.

A regression test initially found old V75 code could retrieve a signed
V77 envelope (but not activate closed context). Separated provider
binding and outbox seals in addition to the task seal; old broker now
cannot recover the envelope. Controlled handoff transaction rollback
leaves actor task active and creates no delivery lease.

An explicit extra review is necessary for asynchronous handoff;
ordinary use should not silently change close semantics. Authorization
remains bounded by the exact source/registry/clock/policy epoch and
current Check; a cancellation after final send check can still race
provider commit. Provider CAS/idempotency/expiry and separate receipt
verification are essential. Protected actor-host/provider credentials,
state and clocks assumed. Fictional only, no real external operations.
