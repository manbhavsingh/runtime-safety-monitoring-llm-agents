# V110: durable conditional wrapper and one-shot delivery

The V108 wrapper was host-created after explicit additional review but not
persisted in the native broker. Preserve exact base V103 capability, review
fingerprint, scope and signed wrapper in a sealed one-shot side record in the
same broker database. Initialize explicitly, require authenticated scope pin on
reopen, reject missing schema. Before persist verify exact current handoff and
base pair, clock and fresh conditional decision inside transaction. Once
stored, no replacement, even when context later changes; new task and fresh
approval is required for another effect. Before worker release, recheck
current handoff and atomically mark attempted. The only automatic behavior
after lost/unknown response or interruption is read-only authenticated receipt
lookup. No blind retry or automatic uncertainty resolution.

Tests: authenticated commit and restart, lost commit response, concurrent
claim, crash after mark, declined/incorrect review, stale context denied,
tampered record cannot be replaced, wrong scope/config restart refusal. All
fictional loopback, trusted host and provider roles, local DB. This design
intentionally sacrifices availability after an unacknowledged no-effect
attempt; full durable clock/state rollback and trusted-process compromise
remain out of scope.
