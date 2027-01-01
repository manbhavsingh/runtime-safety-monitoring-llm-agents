# V42: actual policy authority identity is an independent requirement

Eight frozen CPU tests passed against the official pinned localhost
OpenFGA binary. The namespace-only legacy coordinator accepted two
independently created fixture stores sharing a logical label, and their
actual Check responses differed (true vs false) for the identical
operation. This is a demonstrated trusted configuration ambiguity, not a
model-generated attack, and no actual unauthorized external action was
performed.

V42 atomically initializes an exact immutable authority pin (keyed digest
of logical namespace, actual store ID, model ID, sealed in the same
database as the epoch). Missing or damaged pin fails closed; no retroactive
adoption of legacy state. A reconstructed broker against the same store
and model accepted an exact outstanding grant and committed the authorized
fictional counter once. A different real store with the same namespace
could not open authority or consume that grant. Another actual authorization
model in the original store, independently returning the same positive
Check, was rejected too. A changed input Store descriptor did not redirect
the frozen coordinator. A legacy coordinator's positive result could not
produce a pinned grant. A corrupted seal blocked a previously issued grant
with no effect. Wrong-provider mutation intent did not advance epoch.

A separate localhost proposal process successfully performed source read,
then awaited independent exact write confirmation, then committed the
authorized destination effect after an actual unrelated pinned policy
mutation. The local counters were one each. Full existing + V41 stub +
V42 regression: 321 passing tests (313 previous + 8), no failures.
The tests exercise an actual local policy engine, but scripted client
behavior, not an independent new model benchmark. No isolated monitor
cost measured in this version. Model and store IDs are part of trusted
configuration, not infallible remote identity proof; assumes protected
host/DB and secret, exact pinned binary, authentic provider connection,
cooperative policy mutations, and all effects remain fictional.
No in-place authority rotation or DB migration.
