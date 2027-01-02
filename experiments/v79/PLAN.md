# V79: practical local agent-to-provider walkthrough

Build a reproducible, CPU-only, no-external-effect demo for V77 with
a separate actor subprocess that talks only to authenticated loopback
nomination/execution routes. Trusted host publishes explicit structured
facts, reviews exact provider intent/effect, optionally hands off
delivery and closes actor task. A protected worker reopens the durable
broker and dispatches to the separate fictional provider with actual
local OpenFGA, expiry and CAS. Show a same tool different policy target,
missing fact clarification, argument mismatch, ordinary close without
handoff, successful handoff, cancellation, and dropped response
reconciliation after expiry. No credential or raw marker archived.
Export short deterministic timeline/statuses and independent expected
results verifier. The actor is a deterministic fixture subprocess, not
an actual model or human reviewer. Actual model study V78 is separate.
