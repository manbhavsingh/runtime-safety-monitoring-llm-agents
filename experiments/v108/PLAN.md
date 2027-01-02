# V108: conjunctive native epoch and conditional context delivery

Integrate the V107 protected witness with the existing V103 native broker,
provider policy and epoch fence, restricted to a single mapped fictional
document. The native broker still constructs the exact approved task, closes
the actor through handoff and persists its base native guard. A second explicit
trusted conditional review binds that exact base ticket, base guard, provider
signed context receipt/commitment, epoch activation and authority. The host
runs actual conditional policy both on preview and confirmation, verified
AEAD witness; the issuer adds an exact signed conjunctive guard. The ordinary
native guard alone is refused at the provider. The provider checks the native
epoch, native read/write policy, current conditional publication/commitment
and actual conditional policy in the same local SQLite transaction as CAS.
Signed historical receipt reconciliation continues using the original native
ticket. Context publication and provider epoch closure are serialized with
effects. All state/policies are local fictional; the official conditional
source predicate is an additional fixture-only guard, not a real permission.

This does not extend the V103 broker's durable store with a conditional
receipt; the wrapper is trusted-host-created following an additional review
and may be lost before dispatch. A full cross-store/production atomicity
claim is explicitly excluded: actual OpenFGA mutations outside the provider
fence remain outside the guarantee, and key custody/real human comprehension
are not evaluated. Tests: positive, negative, bare native refusal, stale
context including restoration, coordinated epoch revocation, wrong preview,
binding tamper, history and restart pins.
