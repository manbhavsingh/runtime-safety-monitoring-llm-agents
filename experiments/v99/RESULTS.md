# V99: full epoch-bound guarded runtime

21 focused integration tests pass against actual pinned OpenFGA. The
V97 provider's authenticated observation now carries exact active epoch
and random activation. Broker stores and re-verifies native source
receipt and exposes source epoch/activation in the exact trusted review.
Host checks actual read/write policy and verifies fresh nonce-bound
provider current state matches that observed activation before atomically
persisting exact guarded capability. Separate one-shot worker receives
pair and public receipt key, but no private signing material. Provider
checks exact epoch/activation and actual policy immediately before
fictional commit; old mutation routes rejected.

In addition to V95 healthy, denial, unknown, tamper, cancel-first,
commit-first and lost response/expiry tests, the trusted durable V98
operator coordinates actual policy delete/reopen and restore/reopen.
Previously issued guard is denied in both new activations; prior
approved task with no guard cannot mint after restore. Provider refuses
observations when closed. Previously committed exact historical receipt
remains authentic across coordinated mutation. A fresh re-observation
and new exact reviewed task after restore obtains current epoch 3,
old guard remains denied, fresh guard commits once. Actual out-of-band
post-Check revocation still shows the residual race deliberately.

No real external actions; single cooperative provider, trusted mutation
operator and all relevant mutations respecting its fence, local durable
storage integrity, clocks, authority and role holders assumed. Not a
general AI safety classifier, model alignment proof, or distributed
transaction for arbitrary real services.
