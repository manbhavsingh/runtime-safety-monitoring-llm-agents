# V94: just-in-time actual provider policy Check

Eleven focused tests passed with native Ed25519 cooperative provider
and actual pinned OpenFGA. Signed exact guard envelope binds capability,
principal, resource, fixed read/write relations and authority. Provider
must match its own pinned resource mapping, verifies issuer signature,
rejects the legacy bare mutation route, checks actual policy in its
local commit transaction, then rechecks lease time. The guard record is
sealed in the same local transaction as terminal receipt and document.
Legacy provider reopen, mapping pin changes and modified guard record
do not recover a false terminal receipt.

Stable operation commits once. Removing either viewer or editor from
the actual policy store after issuance but before provider entry
prevents the candidate commit. False denies and exception/unavailable
stays unknown. Wrong scope/role/authority, expired lease and prior
cancellation do not commit. Lost commit response remains recoverable
historically after actual policy revocation and expiry. Provider does
not re-run policy to report history.

**Deliberate counterexample**: revoke actual edit permission immediately
after the final actual true Check but before SQLite commit; commit
still occurs, final actual Check then returns false. The policy engine
was not part of the provider transaction. This demonstrates a smaller
authorization freshness window, not cross-system atomic authorization.
Provider remains cooperative and local; no model inference, external
actions, production credentials, or global guarantee.
