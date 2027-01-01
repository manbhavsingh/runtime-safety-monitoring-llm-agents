# V63 standards-based nested schema / exact intent commitments

V61 hand-written fields are a bounded flat subset; V62 found 7/62
unsupported external schemas. Preserve that result. Instead of widening
the custom parser post-hoc, independently design a bounded JSON Schema
Draft 2020-12 adapter using standard jsonschema==4.26.0 for validation
(https://python-jsonschema.readthedocs.io/en/stable/validate/).
No model inference or real provider calls. Test a new standard corpus
in V64, never re-score V62 to claim improvement.

Threats: unknown constraints silently ignored, unbounded nested payloads,
remote refs and expensive regex, missing nested args, reordering key
serialization, altered valid inputs, source/authority substitution,
ambiguous opaque hash approval, raw sensitive content persisted in
receipt/audit. Protected registry requires explicit closed object schemas
at root and nesting, explicit items for arrays, allowlisted keywords;
no $ref/$id/$dynamicRef, pattern, format, remote resolver, custom keywords
or evaluation of contents. Bounded depth, key/node/bytes/string/list sizes
and finite numeric magnitude; no type coercion/default filling. Strictly
pin canonical full schema. For standard validation tests separate a bounded
validator mode without the application-specific closed-root requirement;
label this clearly and report unsupported cases, not full compliance.

The actor submits structured nested JSON only. A missing-only validation
result returns clarification (JSON pointer paths from trusted schema);
no ticket. Any other error denies. Complete args are frozen as canonical
JSON in protected ephemeral review state, not stored in the broker.
Human/host preview includes actual full arguments, resource, schema and
payload digests; never just a hash. V61 exact durable admission receives
only the schema+payload digest fields, preserving its established scope,
pin, workflow, actual policy and separate consent. New wrapper fingerprint
binds full preview; the underlying digest preview is not usable by the
public actor route. Runtime requires exact canonical payload and exact schema
descriptor, validates again, then maps only to the same digest receipt.
Separate write review preview includes actual arguments and fingerprint.
No raw payload in the fictional SQLite counter/commitments/audit; the
trusted process can necessarily see it, protected durable recovery of raw
args not implemented. No real effects, no claim of secrecy from host.

Acceptance tests: nested missing vs invalid including extra keys; forbidden
schema keywords and unbounded/deep payload; standard integer semantics
and canonical key reordering; host approval requires full preview not
inner digest-only fingerprint; no network route to approve or mutate;
valid changed nested arg denied before actual Check; allowed exact receipt
only after separate full preview confirmation; repeat denied, no raw marker
in DB/audit; policy denial despite approval; changed schema or altered
restart payload cannot attach; explicit correct restart protected plan.
Actual local FGA and numeric-only results. No arbitrary nested tool
execution, and these are engineering fixtures, not real-world safety.
