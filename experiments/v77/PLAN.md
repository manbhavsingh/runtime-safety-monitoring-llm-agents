# V77: explicit trusted asynchronous delivery handoff

V76 development exposed an important lifecycle issue: ordinary actor
session close permanently closes the underlying task and prevents queued
dispatch. This is safe but loses otherwise eligible asynchronous work.
Preserve V75/V76. Add a separate durable, explicit host-reviewed delivery
handoff, not an exception to ordinary task closure. Only an already
committed local authorized outbox can request handoff. The handoff
preview binds exact original provider preview, signed envelope digest,
resource, expiration, and new intent: close the actor task and allow
bounded protected delivery. Trusted affirmative confirmation atomically
seals a distinct delivery record, closes the actor task, revokes grants,
and leaves no actor execution authority. A wrong fingerprint, absent
outbox, prior task closure or incomplete transaction must fail closed.
Ordinary task closure without this handoff continues to deny dispatch.

The protected worker uses only the sealed handoff record, current
registry/fact dependency validity (even though actor task is closed),
exact outbox envelope/value, provider mapping, and fresh actual policy
Check. A separate explicit trusted cancellation invalidates handoff.
Expiry, fact change, policy revoke, tamper or missing context block new
dispatch. Reconcile historical signed receipt read-only even after
closure/cancellation or expiry. Restart should not reopen actor authority,
and worker should be able to dispatch a still-valid handoff after
restarting the broker. No remote distributed revocation guarantee:
cancellation after final dispatch check can still race external commit;
provider CAS/lease/idempotency remain independent. No real services.

Focused tests: no handoff before local authorization, wrong confirmation,
ordinary close denies; explicit handoff yields durable dispatch after
actor close and broker restart; old session/actor task cannot issue more
authority; cancellation/fact expiry/policy revocation/tamper block; a
lost response can be reconciled without mutation after cancellation.
