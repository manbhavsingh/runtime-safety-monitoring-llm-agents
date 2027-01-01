# V73: time-bounded trusted inputs at local effect

Ten focused tests pass using actual pinned OpenFGA and a deterministic
protected clock. Five new freshness tests cover exact deadline boundary
(eligible at 1099 ms, expired at 1100 ms), pending review refusal,
same-value refresh with incremented generation and fresh review,
unrelated expiry with useful receipt preserved, pending effect timeout,
persistent clock rollback refusal across broker restart, concurrent
positive Check followed by deadline expiry (no stale receipt), tampered
lease deadline and deleted clock state fail closed. Four V71 behavior
tests were carried forward, plus a check that old V68/V71 brokers cannot
activate the new plan. All ten pass without skips.

Source TTL policy is protected process configuration (defaults 15 min
for user input and 60 s for app observation; fake clock uses 1000/100 ms).
Sealed issuance and expiration timestamps are included in the complete
approval preview and dependency vector; validity is checked against a
sealed high-water clock in the writer transaction including the final
local receipt. Refreshing an expired observation creates a new version
and requires new explicit approval; policy allow never renews TTL.

This establishes bounded freshness relative to the configured trusted
clock, not observation truth or remote atomicity. Clock freeze, source
changes during the TTL, process/secret compromise, replay of previously
valid sealed DB state, and whole DB rollback remain out of scope.
The older context implementation remains unchanged.
