# V63 standard nested schema and opaque intent commitment

Six focused tests passed (actual local pinned OpenFGA for the integration
subset). V63 replaces hand-written flat type checks at the external
schema boundary with bounded JSON Schema Draft 2020-12 via pinned
jsonschema 4.26.0. Root/nested application objects must be closed and
explicitly typed; remote refs, regex, arbitrary format validation and
unknown schema keywords rejected, input/node/depth/bytes and finite
number limits. Nested missing-only -> clarification without ticket;
other invalid -> deny; validator exception -> unavailable, not a
false invalid prediction. Auth/rate refusal occurs before schema
validation (regression checks both proposal and runtime transports).

Full canonical arguments are held only in protected ephemeral preview;
the underlying V61 approved workflow receives schema and payload digests.
Approving the digest-only preview is rejected, as is actor-side approval.
A separate full effect preview/confirmation is required. Valid but changed
nested value refused before policy; authorized exact value produces one
fictional receipt after actual policy recheck, no repeated effect. Wrong
policy, changed schema, altered protected restart payload and wrong
effect-review fingerprint denied. Test verified a fictional raw marker
absent in local DB/WAL files and metadata-only audit. No guarantee of
privacy from the trusted host, raw data recovery after process loss,
remote action atomicity or real provider authorization.
