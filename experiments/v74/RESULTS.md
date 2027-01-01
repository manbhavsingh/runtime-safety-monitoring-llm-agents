# V74: conditional, idempotent fictional provider

Six focused tests pass, actual localhost HTTP and separate provider
SQLite database. Exactly one of two competing independent clients with
the same expected document revision commits; stale competitor denies.
Commit binds provider/resource/op/version/payload digest/op ID/expiry,
returns a signed exact receipt. Identical replay (even after expiry)
returns historical receipt with no new mutation; conflicting same ID
denies. A simulated lost HTTP response after commit returns unknown;
a restarted provider exposes the same exact historical receipt via a
new HTTP listener, document version remains 2. Invalid signature,
changed content, wrong provider, expected version mismatch, exact
deadline, observed clock rollback, state/receipt seal tamper and missing
clock metadata fail closed for new effects. Provider identity is sealed.

This is a fictional protected provider, not a live external API,
not yet connected to V73 policy/admission. Raw fictional document
value is stored by its own provider (needed for state), not logged.
A signed capability is not a distributed transaction; authority
changes after issuance cannot be recalled by the provider without
another protocol. Host/provider secret/clock/DB integrity and protected
transport boundary are assumed; arbitrary old DB rollback not covered.
