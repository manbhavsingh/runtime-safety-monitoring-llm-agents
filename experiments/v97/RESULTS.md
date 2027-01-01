# V97: coordinated provider-local authorization epoch

Ten focused tests passed with actual pinned OpenFGA and cooperative
native Ed25519 provider. Fourth distinct operator signing role controls
monotonic provider epoch. Close increments epoch, clears activation,
and serializes locally with commit; reopen generates fresh random
activation. Old signed guards or guessed next-epoch activation remain
invalid across reopen. Fresh current state is authenticated with a
per-query nonce; exact historical transition receipt can be retried
after response loss/restart but does not assert current state.
Wrong role, stale transition, tampered fence and legacy mutation route
fail closed. Eight concurrent close/commit races permit only locally
serialized terminal order; after close acknowledgement no new stale
guard may commit. A commit before close remains historical.
Actual policy revocation after a verified close and before reopen
cannot be followed by a stale-guard effect, even after restoring
policy. New current guard can commit if actual policy allows.

Deliberate out-of-band actual mutation after final true provider Check
still permits a commit. Coordination requires all relevant mutation
paths to respect the same provider fence. No global distributed
atomicity or compromised operator/provider/OS/storage claim.
