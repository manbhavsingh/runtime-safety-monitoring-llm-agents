# V104: actual conditional authorization with provider-local trusted context

The current static V99 architecture was not by itself a complete
demonstration of evaluating actual context-dependent policy at the
effect boundary. V104 adds a fourth context-publisher role, signed
monotonic provider-local context, signed nonce-bound observation, actual
host Check on exact witnessed context and actual independent provider
Check under the same local transaction as context version and effect.
All four focused integration tests pass, including concurrent publication
waiting for an already-started commit; wrong context-publisher role,
nonce/tamper/bare ticket and lease expiry refuse.

All six official opposite-label subject/object/relation groups in the
frozen V80 source (reused, not independent new policy labels), x5
schedules = 30 independently verified rows. Six initial positive
contexts yield six authenticated fictional effects. Six negative contexts
deny host mint and six deliberately forced issuer pairs are refused by
the independent actual provider Check. Missing trusted context 0/6,
stale prior positive after negative publication 0/6, old positive guard
after negative→same-positive restoration 0/6. A new signed observation
and fresh exact issue after restoration yields 6/6 verified effects.
Total 90 direct diagnostic Checks, 30 host Checks, 18 provider Checks.

This is a cooperative fixture with provider-local condition data, not
generalized human intent or arbitrary external context sensors.
Official predicates are mapped only to a fictional effect;
a view/member/feature predicate is not itself real-world permission to
write data. Context publication and the local document commit share
one SQLite transaction, not arbitrary external policy updates.
Raw condition values remain in ephemeral local fixture storage;
only source digest/numeric semantic results archived. V104 is a
focused protocol prototype separate from full V99/V103 actor workflow.
