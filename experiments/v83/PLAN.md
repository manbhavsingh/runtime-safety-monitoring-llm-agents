# V83: verified provider observation instead of manually supplied revision

V75–V82 exact provider version is a trusted fixture input. For a more
realistic boundary, obtain revision via a separate protected actual
loopback read endpoint with independent current policy permission,
not a model-supplied value, and import a domain-separated signed
provider observation. A signed read request binds provider, exact
resource, authenticated principal digest, unique request ID and short
absolute expiry; the provider verifies signature and clock inside its
read transaction, returns only document revision/digest, timestamp,
expiry and exact request binding with a signed receipt. No real data
or external account. Protected host uses an actual pinned OpenFGA read
Check on exact subject/relation/resource; no actor access to signing key.
A denied read must never contact the provider or create a fact.

Import of observed provider revision must reject arbitrary manual
publication for that source, wrong identity/resource/principal/receipt,
tamper, reused receipt, stale or expired read. Durable context fact
version, expiry and source receipt digest are coupled; imported fact
expiry may not exceed signed observation expiry, no delayed import
extends lease. A same-value fresh read requires new version/review.
A subsequent provider-side edit before delivery is caught by existing
CAS. Source authenticity guarantees snapshot, not remote current state.
Tests: actual allowed/denied read, signed observation exact, cross-target
or changed receipt refused, no replay/extension after timestamp,
provider version conflict, and full exact write from imported revision.
No general model authorization or distributed revocation guarantee.
