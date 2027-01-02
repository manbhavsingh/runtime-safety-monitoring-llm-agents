# V97: coordinated provider-local authorization epoch fence

V94/V95 direct Check shrinks but cannot close the cross-system race against
out-of-band policy mutation. Add a fourth independent Ed25519 trusted
policy-operator role, with provider-local monotonic signed epoch state
serialized with document commit. Guard includes exact provider epoch.
A trusted policy operator must close the active epoch and verify the
provider's signed current closed state before changing policy; close
increments the epoch, so all previously issued guards remain stale even
after verified mutation and reopening. Reopen requires matching signed
operator request for the closed epoch. No new guard can commit while
closed. Commit-before-close is historical, not retroactively prevented.
Signed exact fence receipts/status and retries distinguish history from
current state. Persist provider state and fence receipt in the same local
transaction. Reject old protocol, wrong role, stale epoch and tamper.

Tests: close-first fences escaped capability, commit-first history, restore
policy then reopen still old guard denied, healthy new epoch, actual
mutate/revoke only after verified close, unknown/unavailable remains
fail closed, stale/wrong admin requests, restart and receipt loss/recovery,
concurrent provider close vs commit. Explicitly retain out-of-band race
counterexample; only coordinated trusted mutation path is covered. This
is cooperative local provider protocol, not distributed transaction
across multiple providers, production key store, or against malicious
admin/provider/OS/full storage rollback.

Epoch guards also carry the fresh random provider activation identifier
issued only when that epoch opens; a guessed next-epoch guard cannot
become valid automatically on reopen. Current-state query uses a fresh
client nonce signed in response, separate from historical transition
receipts. A trusted operator may only mutate after verifying current
closed state, not an old close receipt.
