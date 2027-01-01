# V17 host-only post-crash outcome reconciliation

Goal: after a V16 review response or session cache is lost, determine whether the exact fictional operation committed without invoking it again. Preserve all preceding versions.

Architecture: a separate trusted-host library reads the already-durable V8 completed-request and consumed-grant records as one read-only SQLite snapshot. It takes a trusted Scope and the exact frozen V14 proposal; reconstructs the same counter arguments and keyed request and argument tags; joins by scope and grant; returns only committed/true when the exact record matches. Same ID with other arguments is conflict/unknown; absent, malformed, unavailable or inconsistent is unknown/null, never retry permission. It cannot approve, execute, expose secrets, write any business state, or accept agent HTTP requests. This is a local fictional SQLite experiment, not a durable review UI or proof of real-world exactly-once delivery.

Test-first tasks:
1. Write tests for committed after actual V16 response becomes unknown and new host loses volatile tickets; a read-only observer sees exact outcome, state remains one, audit unchanged.
2. Test same ID with different proposal and same proposal/ID under other scope, pending/unconfirmed review, unknown file/invalid input, reopened read-only database, closed scope historical reconciliation, actual worker process exits before commit and immediately after commit with no response. Fail first due absent library.
3. Implement standard-library-only reconcile(database, scope, proposal) returning immutable Observation(status, applied, reason), no raw identifiers or text. Use URI mode=ro plus query_only and a single read transaction; strict validated V14 schema and V8 HMAC tags; reject incompatible schema/row integrity. No automatic retry or user-facing endpoint.
4. Run local tests and entire regression suite. Document limitations: database integrity and trusted host required, no recovery for external effects, no inferred safe-to-repeat outcome without record, hot journal read may temporarily fail closed, no defense against compromised DB or host. Record numeric results only.
