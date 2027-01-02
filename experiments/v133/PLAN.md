# V133: independent identity and provider enforcement

**Goal:** Prove an isolated staging integration with a real Keycloak IdP, TLS on loopback, exact approval preview, scoped agent delegation, provider-side atomic writes and signed receipts.

**Constraints:** Synthetic data only; no public deployment or actual customers. Original V128–132 and main unchanged. No paid services. Identity test client obtains access tokens via authorization-code + S256 PKCE; never use password grant. Automated login/approval simulates users, not human study. Test distinct customer identity, wrong audience, expiry/logout, refusal, mutation/replay/race, receipt integrity and process restart. Document external-revocation race and trust boundaries.

**Approach:** Reuse V128 atomic domain implementation, put external identity validation and role-specific routes in independent provider process. Service checks issuer/audience/client/token type and live token introspection. Session capabilities remain scoped to the authenticated customer with no underlying login secret exposed. Provider signs commit receipts in same transaction, verifier checks public key independently. Use real Keycloak 26.8.4 pinned release and generated loopback TLS fixture; no handwritten IdP.

## Tasks
1. Build acceptance test runner performing real TLS requests and asserting approval/denial cases, and run it before implementation.
2. Implement provider with role separation, ephemeral live-token mapping, bounded delegation, exact review and Ed25519 signed receipt.
3. Configure ephemeral Keycloak realm and synthetic test clients; run integration from fresh state, verify receipts and complete provider state.
4. Archive redacted result rows and reproducibility instructions; verify V128 tests unchanged and publish only research branch.
