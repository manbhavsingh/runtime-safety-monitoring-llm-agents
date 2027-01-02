# V90: paired policy-transfer cancellation evaluation

Reuse all 53 exact read/write keys from the pinned official policy
source V85 (not independent held-out agents/labels). Cross each with
five predeclared schedules: stable trusted worker, cancellation before
an already-issued write reaches the provider, commit before cancellation,
lost cancellation response and restart after expiry, local-only cancellation
with a pre-issued write followed by remote cancellation. Last schedule
is deliberately a counterexample to claiming local cancellation prevents
a previously authorized in-flight effect. No fresh candidate after local
cancel. Denied source pairs cannot obtain a handoff or signed ticket.
Evaluate actual pinned policy calls against official labels, raw document
state, exact terminal receipt verification, and reviews. Record results
even when they contradict an intuitive safety claim. Fictional loopback;
no real external effect. No generalized agent-safety estimate.
