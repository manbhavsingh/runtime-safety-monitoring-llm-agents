# V105: minimized salted conditional context for the delivery worker

V104's full context receipt passed official conditional data to the
delivery worker. V105 signs only an exact context-version commitment;
separate trusted observation response gives raw context and fresh
random 256-bit provider salt to the host for actual policy Check.
Worker receives just signed digest, exact ticket/guard, benign payload
and receipt public key. Provider re-verifies commitment from its
locally sealed current context and checks actual policy before CAS.
Publisher/source/issuer/receipt roles and expiry remain explicit.
The host rejects mismatched witnesses; old guards cannot be reused
after publishing even the same positive context under a new salted
version. Five focused tests pass, including actual contextual
publication serialized against commit.

All 30 V104 source-group/fault rows were repeated and independently
verified **exactly identical other semantics**, including 6/6 stable,
6/6 fresh restoration, 0/6 forced-negative, 0/6 missing, 0/6 stale and
0/6 restored old effects. 30 actual one-shot worker requests used
no raw context, salt or witness fields; the worker itself validates
that absence. Twelve paired positive/negative size-only signed
capability constructions (no dispatch) used 19,794 bytes before vs
19,344 after (2.27% smaller), raw worker context fields 12→0.
The key improvement is data minimization, not bandwidth or generalized
privacy. Random salt prevents straightforward offline low-entropy
guessing without the witness; trusted host/provider still see raw
context and no real network/security or adversarial OS isolation
is claimed. Hashes/numeric outcomes only archived; no external effects.
